from django.db import models
from django.conf import settings
from projects.models import Project, ProjectMilestone
from proposals.models import Proposal


class PaymentTransaction(models.Model):
    STATUS_CHOICES = (
        ('created', 'Created'),
        ('authorized', 'Authorized'),
        ('paid', 'Paid / Captured'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )

    TRANSACTION_TYPE_CHOICES = (
        ('milestone_escrow', 'Milestone Escrow Deposit'),
        ('wallet_deposit', 'Wallet Deposit'),
        ('proposal_hire', 'Proposal Hire Escrow'),
        ('direct_payment', 'Direct Payment'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='payments'
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments'
    )
    milestone = models.ForeignKey(
        ProjectMilestone,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments'
    )
    proposal = models.ForeignKey(
        Proposal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments'
    )

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=255, blank=True, null=True)
    
    transaction_type = models.CharField(max_length=30, choices=TRANSACTION_TYPE_CHOICES, default='wallet_deposit')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='created')
    description = models.CharField(max_length=255, blank=True, default='')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.status.upper()}] ₹{self.amount} by {self.user.username} ({self.razorpay_order_id})"
