from django.db import models
from django.conf import settings
from projects.models import Project


class Proposal(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('under_review', 'Under Review'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    )

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='proposals'
    )
    freelancer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='proposals'
    )
    bid_amount = models.DecimalField(max_digits=12, decimal_places=2)
    estimated_timeline = models.CharField(max_length=100, default='1 to 3 months')
    pitch = models.TextField(help_text='Cover letter or proposal pitch')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('project', 'freelancer')

    def __str__(self):
        return f"{self.freelancer.username} - {self.project.title} (₹{self.bid_amount})"
