from django.db import models
from django.conf import settings


class Project(models.Model):
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('closed', 'Closed'),
    )

    CATEGORY_CHOICES = (
        ('Blockchain & Smart Contracts', 'Blockchain & Smart Contracts'),
        ('AI & Machine Learning', 'AI & Machine Learning'),
        ('Web Development', 'Web Development'),
        ('Mobile Applications', 'Mobile Applications'),
        ('Design & UI/UX', 'Design & UI/UX'),
        ('Other', 'Other'),
    )

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='posted_projects'
    )
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=100, choices=CATEGORY_CHOICES, default='Web Development')
    duration = models.CharField(max_length=100, default='1 to 3 months')
    description = models.TextField()
    skills_required = models.CharField(max_length=255, blank=True, help_text='Comma-separated skills')
    payment_model = models.CharField(max_length=50, default='Fixed-Price Milestones')
    budget = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def skills_list(self):
        if self.skills_required:
            return [s.strip() for s in self.skills_required.split(',') if s.strip()]
        return []

    @property
    def proposals_count(self):
        return self.proposals.count()


class ProjectMilestone(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='milestones')
    title = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.project.title} - {self.title}"
