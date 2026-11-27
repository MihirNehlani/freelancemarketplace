from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_save
from django.dispatch import receiver


class User(AbstractUser):
    ROLE_CHOICES = (
        ("client", "Client"),
        ("freelancer", "Freelancer"),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES
    )

    phone_number = models.CharField(
        max_length=15,
        blank=True,
        null=True
    )

    profile_picture = models.ImageField(
        upload_to="profiles/",
        blank=True,
        null=True
    )

    email_verified = models.BooleanField(
        default=False
    )

    two_factor_enabled = models.BooleanField(
        default=False
    )

    def __str__(self):
        return self.username


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class ClientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='client_profile')
    company_name = models.CharField(max_length=255, blank=True)
    company_website = models.URLField(blank=True)
    bio = models.TextField(blank=True, help_text="Brief description about the client or company")
    location = models.CharField(max_length=100, blank=True)
    
    # New fields for client onboarding
    job_title = models.CharField(max_length=255, blank=True)
    company_type = models.CharField(max_length=100, blank=True)
    industry = models.CharField(max_length=100, blank=True)
    company_size = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    timezone = models.CharField(max_length=100, blank=True, null=True)
    
    # Hiring preferences fields
    talent_categories = models.TextField(blank=True, help_text="Comma-separated selected categories")
    preferred_skills = models.ManyToManyField(Skill, blank=True, related_name='clients')
    typical_project_type = models.CharField(max_length=255, blank=True)
    typical_project_budget = models.CharField(max_length=100, blank=True)
    hiring_frequency = models.CharField(max_length=100, blank=True)
    primary_goal = models.CharField(max_length=255, blank=True)
    
    # Onboarding status fields
    onboarding_step = models.CharField(
        max_length=20,
        default='profile'
    )
    onboarding_completed = models.BooleanField(default=False)
    profile_completion_percentage = models.IntegerField(default=0)

    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_spent = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Client: {self.user.username}"


class ClientPaymentMethod(models.Model):
    client_profile = models.ForeignKey(ClientProfile, on_delete=models.CASCADE, related_name='payment_methods')
    provider = models.CharField(max_length=50) # e.g. card, razorpay, stripe
    provider_reference = models.CharField(max_length=255, blank=True, null=True)
    last_four = models.CharField(max_length=4, blank=True, null=True)
    card_brand = models.CharField(max_length=50, blank=True, null=True)
    status = models.CharField(max_length=20, default='active')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.provider} for {self.client_profile.user.username}"


class FreelancerProfile(models.Model):
    EXPERIENCE_LEVEL_CHOICES = (
        ('entry', 'Entry Level'),
        ('intermediate', 'Intermediate'),
        ('expert', 'Expert'),
    )

    YEARS_OF_EXPERIENCE_CHOICES = (
        ('less_1', 'Less than 1 year'),
        ('1_2', '1–2 years'),
        ('2_5', '2–5 years'),
        ('5_10', '5–10 years'),
        ('10_plus', '10+ years'),
    )

    ONBOARDING_STEP_CHOICES = (
        ('profile', 'Profile Setup'),
        ('verification', 'Identity Verification'),
        ('payout', 'Payout Setup'),
        ('complete', 'Complete'),
    )

    VERIFICATION_STATUS_CHOICES = (
        ('not_started', 'Not Started'),
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    )

    PAYOUT_STATUS_CHOICES = (
        ('not_configured', 'Not Configured'),
        ('pending', 'Pending Verification'),
        ('verified', 'Verified'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='freelancer_profile')
    title = models.CharField(max_length=255, blank=True, help_text="e.g. Full Stack Python Developer")
    bio = models.TextField(blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name='freelancers')
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    experience_level = models.CharField(
        max_length=20,
        choices=EXPERIENCE_LEVEL_CHOICES,
        default='intermediate'
    )
    years_of_experience = models.CharField(
        max_length=20,
        choices=YEARS_OF_EXPERIENCE_CHOICES,
        blank=True,
        null=True
    )
    currency = models.CharField(max_length=10, default='INR')
    country = models.CharField(max_length=100, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    timezone = models.CharField(max_length=100, blank=True, null=True)
    
    # Onboarding state fields
    onboarding_step = models.CharField(
        max_length=20,
        choices=ONBOARDING_STEP_CHOICES,
        default='profile'
    )
    onboarding_completed = models.BooleanField(default=False)
    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_STATUS_CHOICES,
        default='not_started'
    )
    payout_status = models.CharField(
        max_length=20,
        choices=PAYOUT_STATUS_CHOICES,
        default='not_configured'
    )
    profile_completion_percentage = models.IntegerField(default=0)
    
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_earnings = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    portfolio_website = models.URLField(blank=True)
    github_profile = models.URLField(blank=True)
    linkedin_profile = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Freelancer: {self.user.username}"


class FreelancerLanguage(models.Model):
    PROFICIENCY_CHOICES = (
        ('basic', 'Basic'),
        ('conversational', 'Conversational'),
        ('fluent', 'Fluent'),
        ('native', 'Native'),
    )
    freelancer_profile = models.ForeignKey(FreelancerProfile, on_delete=models.CASCADE, related_name='languages')
    language_name = models.CharField(max_length=100)
    proficiency = models.CharField(max_length=20, choices=PROFICIENCY_CHOICES)

    def __str__(self):
        return f"{self.language_name} ({self.proficiency})"


class WorkExperience(models.Model):
    freelancer_profile = models.ForeignKey(FreelancerProfile, on_delete=models.CASCADE, related_name='experiences')
    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    currently_working = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.title} at {self.company}"


class Education(models.Model):
    freelancer_profile = models.ForeignKey(FreelancerProfile, on_delete=models.CASCADE, related_name='educations')
    degree = models.CharField(max_length=255)
    institution = models.CharField(max_length=255)
    field_of_study = models.CharField(max_length=255)
    start_year = models.IntegerField()
    end_year = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.degree} from {self.institution}"


class PayoutMethod(models.Model):
    PAYOUT_TYPE_CHOICES = (
        ('bank', 'Bank Account'),
        ('paypal', 'PayPal'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='payout_method')
    payout_type = models.CharField(max_length=20, choices=PAYOUT_TYPE_CHOICES)
    country = models.CharField(max_length=100, blank=True, null=True)
    currency = models.CharField(max_length=20, blank=True, null=True)
    status = models.CharField(max_length=20, default='pending') # pending, verified
    
    # Financial fields securely masked
    bank_name = models.CharField(max_length=255, blank=True, null=True)
    account_holder_name = models.CharField(max_length=255, blank=True, null=True)
    masked_account_number = models.CharField(max_length=50, blank=True, null=True)
    encrypted_details = models.TextField(blank=True, null=True, help_text="Secure encrypted JSON for banking fields")
    paypal_email = models.EmailField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.payout_type} for {self.user.username}"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        if instance.role == 'client':
            ClientProfile.objects.get_or_create(user=instance)
        elif instance.role == 'freelancer':
            FreelancerProfile.objects.get_or_create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if instance.role == 'client':
        ClientProfile.objects.get_or_create(user=instance)
    elif instance.role == 'freelancer':
        FreelancerProfile.objects.get_or_create(user=instance)
