from django.test import TestCase, Client, RequestFactory
from django.urls import reverse
from accounts.models import User, FreelancerProfile, ClientProfile
from accounts.views import get_user_redirect_url
from accounts.adapter import CustomAccountAdapter, CustomSocialAccountAdapter


class AccountAuthenticationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.rf = RequestFactory()

        # Create test freelancer user
        self.freelancer = User.objects.create_user(
            username='alex_freelancer',
            email='alex@example.com',
            password='SecurePassword123!',
            role='freelancer',
            first_name='Alex',
            last_name='Dev'
        )

        # Create test client user
        self.client_user = User.objects.create_user(
            username='sarah_client',
            email='sarah@example.com',
            password='SecurePassword123!',
            role='client',
            first_name='Sarah',
            last_name='Manager'
        )

    def test_login_with_username_freelancer(self):
        response = self.client.post('/accounts/login/', {
            'username': 'alex_freelancer',
            'password': 'SecurePassword123!'
        })
        self.assertEqual(response.status_code, 302)
        # Pending onboarding redirects to onboarding
        self.assertIn(response.url, [reverse('freelancer_onboarding'), reverse('freelancer_dashboard')])

    def test_login_with_email_case_insensitive(self):
        response = self.client.post('/accounts/login/', {
            'username': 'ALEX@EXAMPLE.COM',
            'password': 'SecurePassword123!'
        })
        self.assertEqual(response.status_code, 302)

    def test_login_with_username_client(self):
        response = self.client.post('/accounts/login/', {
            'username': 'sarah_client',
            'password': 'SecurePassword123!'
        })
        self.assertEqual(response.status_code, 302)
        self.assertIn(response.url, [reverse('client_onboarding'), reverse('client_dashboard')])

    def test_login_with_email_client(self):
        response = self.client.post('/accounts/login/', {
            'username': 'sarah@example.com',
            'password': 'SecurePassword123!'
        })
        self.assertEqual(response.status_code, 302)

    def test_invalid_password(self):
        response = self.client.post('/accounts/login/', {
            'username': 'alex_freelancer',
            'password': 'WrongPassword999'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username/email or password.")

    def test_redirect_destination_after_onboarding_completed(self):
        # Mark freelancer profile completed
        f_profile = FreelancerProfile.objects.get(user=self.freelancer)
        f_profile.onboarding_completed = True
        f_profile.save()

        redirect_target = get_user_redirect_url(self.freelancer)
        self.assertEqual(redirect_target, 'freelancer_dashboard')

        # Mark client profile completed
        c_profile = ClientProfile.objects.get(user=self.client_user)
        c_profile.onboarding_completed = True
        c_profile.save()

        redirect_target_client = get_user_redirect_url(self.client_user)
        self.assertEqual(redirect_target_client, 'client_dashboard')

    def test_custom_adapters_redirect_resolution(self):
        req = self.rf.get('/')
        req.user = self.freelancer
        adapter = CustomAccountAdapter()
        social_adapter = CustomSocialAccountAdapter()

        self.assertIn(adapter.get_login_redirect_url(req), ['/dashboard/freelancer/', '/accounts/onboarding/freelancer/'])
        self.assertIn(social_adapter.get_login_redirect_url(req), ['/dashboard/freelancer/', '/accounts/onboarding/freelancer/'])