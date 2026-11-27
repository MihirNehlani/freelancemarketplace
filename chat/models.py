from django.db import models
from django.conf import settings
from django.db.models import Q


class ConnectionRequest(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
    )

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_connection_requests'
    )
    freelancer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_connection_requests'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['client', 'freelancer'],
                name='unique_client_freelancer_connection'
            )
        ]

    def __str__(self):
        return f"{self.client.username} -> {self.freelancer.username} ({self.status})"


def are_users_connected(user1, user2):
    if not user1 or not user2 or not user1.is_authenticated or not user2.is_authenticated:
        return False
    if user1.id == user2.id:
        return True
    if getattr(user1, 'is_superuser', False) or getattr(user2, 'is_superuser', False):
        return True
    return ConnectionRequest.objects.filter(
        (Q(client=user1, freelancer=user2) | Q(client=user2, freelancer=user1)) &
        Q(status='accepted')
    ).exists()


class Message(models.Model):
    MESSAGE_TYPE_CHOICES = (
        ('text', 'Text'),
        ('meeting', 'Meeting'),
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_messages'
    )
    content = models.TextField()
    file = models.FileField(upload_to='chat_attachments/', blank=True, null=True)
    message_type = models.CharField(
        max_length=20,
        choices=MESSAGE_TYPE_CHOICES,
        default='text'
    )
    meeting = models.ForeignKey(
        'meetings.Meeting',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chat_messages'
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.sender.username} -> {self.recipient.username} ({self.message_type}): {self.content[:30]}"
