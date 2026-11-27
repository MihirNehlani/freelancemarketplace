from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.account.adapter import DefaultAccountAdapter
from django.urls import reverse


class CustomAccountAdapter(DefaultAccountAdapter):
    def get_login_redirect_url(self, request):
        user = request.user
        if user.is_authenticated:
            if user.role == 'client':
                from accounts.models import ClientProfile
                profile, _ = ClientProfile.objects.get_or_create(user=user)
                if not profile.onboarding_completed:
                    return reverse('client_onboarding')
                return reverse('client_dashboard')
            elif user.role == 'freelancer':
                from accounts.models import FreelancerProfile
                profile, _ = FreelancerProfile.objects.get_or_create(user=user)
                if not profile.onboarding_completed:
                    return reverse('freelancer_onboarding')
                return reverse('freelancer_dashboard')
            else:
                from accounts.models import FreelancerProfile
                user.role = 'freelancer'
                user.save(update_fields=['role'])
                profile, _ = FreelancerProfile.objects.get_or_create(user=user)
                if not profile.onboarding_completed:
                    return reverse('freelancer_onboarding')
                return reverse('freelancer_dashboard')
        return reverse('home')


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def is_auto_signup_allowed(self, request, sociallogin):
        # Enable seamless auto signup for Google
        return True

    def pre_social_login(self, request, sociallogin):
        # Auto-connect Google account to existing user by email if already registered
        if sociallogin.is_existing:
            return

        email = sociallogin.account.extra_data.get('email')
        if email:
            try:
                from accounts.models import User
                existing_user = User.objects.filter(email__iexact=email).first()
                if existing_user:
                    sociallogin.connect(request, existing_user)
            except Exception:
                pass

    def save_user(self, request, sociallogin, form=None):
        # Retrieve the user object from super
        user = super().save_user(request, sociallogin, form)
        
        # Determine the role
        role = request.session.get('social_signup_role')
        if form and hasattr(form, 'cleaned_data') and form.cleaned_data.get('role'):
            user.role = form.cleaned_data.get('role')
        elif role in ['client', 'freelancer']:
            user.role = role
        elif not user.role:
            user.role = 'freelancer' # safe default
        
        # Save the user with the role
        user.save()

        if user.role == 'client':
            from accounts.models import ClientProfile
            ClientProfile.objects.get_or_create(user=user)
        elif user.role == 'freelancer':
            from accounts.models import FreelancerProfile
            FreelancerProfile.objects.get_or_create(user=user)

        return user

    def get_login_redirect_url(self, request):
        user = request.user
        if user.is_authenticated:
            if user.role == 'client':
                from accounts.models import ClientProfile
                profile, _ = ClientProfile.objects.get_or_create(user=user)
                if not profile.onboarding_completed:
                    return reverse('client_onboarding')
                return reverse('client_dashboard')
            elif user.role == 'freelancer':
                from accounts.models import FreelancerProfile
                profile, _ = FreelancerProfile.objects.get_or_create(user=user)
                if not profile.onboarding_completed:
                    return reverse('freelancer_onboarding')
                return reverse('freelancer_dashboard')
            else:
                from accounts.models import FreelancerProfile
                user.role = 'freelancer'
                user.save(update_fields=['role'])
                profile, _ = FreelancerProfile.objects.get_or_create(user=user)
                if not profile.onboarding_completed:
                    return reverse('freelancer_onboarding')
                return reverse('freelancer_dashboard')
        return reverse('home')
