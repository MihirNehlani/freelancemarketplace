import uuid
import secrets
from datetime import datetime, timedelta
from django.db import models
from django.conf import settings
from django.utils import timezone


def generate_meeting_code():
    """Generates a secure non-sequential meeting code (e.g., MTG-7F82K91A)."""
    return f"MTG-{secrets.token_hex(4).upper()}"


class Meeting(models.Model):
    STATUS_CHOICES = (
        ('scheduled', 'Scheduled'),
        ('active', 'Active'),
        ('ended', 'Ended'),
        ('cancelled', 'Cancelled'),
    )

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='meetings'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_meetings'
    )
    participant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='participating_meetings'
    )
    title = models.CharField(max_length=255)
    scheduled_date = models.DateField(db_index=True)
    scheduled_time = models.TimeField()
    duration_minutes = models.PositiveIntegerField(default=30)
    meeting_code = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        default=generate_meeting_code
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='scheduled',
        db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-scheduled_date', '-scheduled_time']
        indexes = [
            models.Index(fields=['project', 'status']),
            models.Index(fields=['scheduled_date', 'scheduled_time']),
        ]

    def __str__(self):
        return f"{self.title} ({self.meeting_code}) - {self.status}"

    def get_scheduled_datetime(self):
        """Returns timezone-aware datetime of scheduled meeting start."""
        if not self.scheduled_date or not self.scheduled_time:
            return None
        combined = datetime.combine(self.scheduled_date, self.scheduled_time)
        return timezone.make_aware(combined, timezone.get_current_timezone())

    def get_scheduled_end_datetime(self):
        """Returns timezone-aware datetime of scheduled meeting end."""
        start_dt = self.get_scheduled_datetime()
        if not start_dt:
            return None
        return start_dt + timedelta(minutes=self.duration_minutes)

    def is_user_authorized(self, user):
        """
        Check if user is allowed to access/join this meeting.
        Authorized users:
        - Project client
        - Freelancer with proposal on this project
        - Explicit meeting participant
        - Meeting creator
        - Superuser
        """
        if not user or not user.is_authenticated:
            return False
        if getattr(user, 'is_superuser', False):
            return True
        if self.project.client_id == user.id:
            return True
        if self.created_by_id == user.id:
            return True
        if self.participant_id and self.participant_id == user.id:
            return True
        # Check if freelancer on project
        if self.project.proposals.filter(freelancer=user).exists():
            return True
        return False

    def check_joinability(self, user=None):
        """
        Evaluates join eligibility.
        Returns tuple (can_join: bool, message: str, code: str).
        """
        if self.status == 'cancelled':
            return False, 'This meeting has been cancelled.', 'cancelled'

        if self.status == 'ended':
            return False, 'This meeting has ended.', 'ended'

        # If already active, authorized users can join right now
        if self.status == 'active':
            return True, 'Meeting is currently active.', 'active'

        # For scheduled status, check window
        scheduled_start = self.get_scheduled_datetime()
        if not scheduled_start:
            return True, 'Meeting is ready.', 'ready'

        now = timezone.now()
        early_window_minutes = getattr(settings, 'MEETING_EARLY_JOIN_MINUTES', 15)
        earliest_join_time = scheduled_start - timedelta(minutes=early_window_minutes)

        if now < earliest_join_time:
            diff = earliest_join_time - now
            mins_left = max(1, int(diff.total_seconds() // 60))
            time_display = scheduled_start.strftime("%I:%M %p")
            return (
                False,
                f"Meeting scheduled for {time_display}. The room opens {early_window_minutes} minutes before start (in ~{mins_left} min).",
                'too_early'
            )

        return True, 'Meeting room is open.', 'open'

    def is_joinable_now(self):
        can_join, _, _ = self.check_joinability()
        return can_join

    def other_participant_for(self, user):
        """Returns the other expected participant in the meeting."""
        if not user or not user.is_authenticated:
            return None
        if self.project.client_id == user.id:
            return self.participant or self.created_by
        return self.project.client
