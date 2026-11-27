from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from accounts.models import FreelancerProfile, Skill, WorkExperience
from projects.models import Project
from proposals.models import Proposal

User = get_user_model()


class AIFeaturesTestCase(TestCase):
    def setUp(self):
        # Create client user
        self.client_user = User.objects.create_user(
            username='client_alice',
            email='alice@example.com',
            password='password123',
            role='client',
            first_name='Alice',
            last_name='Smith'
        )

        # Create freelancer user
        self.freelancer_user = User.objects.create_user(
            username='freelancer_bob',
            email='bob@example.com',
            password='password123',
            role='freelancer',
            first_name='Bob',
            last_name='Developer'
        )

        # Setup freelancer profile with skills and experience
        self.profile = FreelancerProfile.objects.get(user=self.freelancer_user)
        self.profile.title = 'Full-Stack Python & React Developer'
        self.profile.bio = 'Experienced full-stack developer specializing in Django REST framework, React, PostgreSQL, and scalable web apps.'
        self.profile.hourly_rate = 50.00
        self.profile.experience_level = 'expert'
        self.profile.years_of_experience = '2_5'
        self.profile.country = 'United States'
        self.profile.city = 'San Francisco'
        self.profile.onboarding_completed = True
        self.profile.save()

        # Add skills
        self.skill_react = Skill.objects.create(name='React')
        self.skill_django = Skill.objects.create(name='Django')
        self.skill_postgres = Skill.objects.create(name='PostgreSQL')
        self.profile.skills.add(self.skill_react, self.skill_django, self.skill_postgres)

        # Add work experience
        WorkExperience.objects.create(
            freelancer_profile=self.profile,
            title='Senior Backend Engineer',
            company='Tech Corp',
            start_date='2022-01-01',
            currently_working=True,
            description='Designed and implemented scalable RESTful microservices in Django and React.'
        )

        # Create open project
        self.project = Project.objects.create(
            client=self.client_user,
            title='Real-time Marketplace Platform with React and Django',
            category='Web Development',
            duration='1 to 3 months',
            description='Build a modern freelance platform with WebSockets, escrow payments, and dashboard analytics.',
            skills_required='React, Django, PostgreSQL, Docker',
            budget=3500.00,
            status='open'
        )

        self.client_session = Client()

    def test_project_match_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        response = self.client_session.post(
            '/api/ai/project-match/',
            data={'project_id': self.project.id},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('match_percentage', data['data'])
        self.assertIn('matched_skills', data['data'])
        self.assertIn('missing_skills', data['data'])
        self.assertGreaterEqual(data['data']['match_percentage'], 50)

    def test_project_analyze_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        response = self.client_session.post(
            '/api/ai/project-analyze/',
            data={'project_id': self.project.id},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('complexity', data['data'])
        self.assertIn('potential_risks', data['data'])
        self.assertIn('client_questions', data['data'])

    def test_generate_proposal_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        response = self.client_session.post(
            '/api/ai/generate-proposal/',
            data={'project_id': self.project.id},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('pitch', data['data'])
        self.assertIn('milestone_recommendations', data['data'])

    def test_improve_proposal_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        initial_pitch = "I can build your project in React and Django. I have 3 years experience."
        response = self.client_session.post(
            '/api/ai/improve-proposal/',
            data={
                'project_id': self.project.id,
                'pitch': initial_pitch,
                'mode': 'professional'
            },
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('improved_pitch', data['data'])

    def test_generate_profile_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        response = self.client_session.post(
            '/api/ai/generate-profile/',
            data={'target_action': 'bio'},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('bio', data['data'])

    def test_skill_gap_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        response = self.client_session.post(
            '/api/ai/skill-gap/',
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('strong_skills', data['data'])
        self.assertIn('missing_skills', data['data'])
        self.assertIn('learning_roadmap', data['data'])

    def test_pricing_assistant_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        response = self.client_session.post(
            '/api/ai/pricing/',
            data={'project_id': self.project.id},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('recommended_bid', data['data'])
        self.assertIn('milestones', data['data'])

    def test_interview_prep_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        # 1. Generate questions
        response = self.client_session.post(
            '/api/ai/interview/',
            data={'project_id': self.project.id, 'action': 'generate_questions'},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('questions', data['data'])

        # 2. Evaluate answer
        eval_resp = self.client_session.post(
            '/api/ai/interview/',
            data={
                'project_id': self.project.id,
                'action': 'evaluate_answer',
                'question_text': 'How do you handle Django REST API authentication?',
                'answer_text': 'I use JWT tokens with SimpleJWT and custom permission classes.'
            },
            content_type='application/json'
        )
        self.assertEqual(eval_resp.status_code, 200)
        eval_data = eval_resp.json()
        self.assertTrue(eval_data['success'])
        self.assertIn('feedback', eval_data['data'])

    def test_portfolio_analysis_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        response = self.client_session.post(
            '/api/ai/portfolio-analysis/',
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('portfolio_score', data['data'])

    def test_dashboard_insights_endpoint(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        response = self.client_session.get('/api/ai/dashboard-insights/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('insights', data['data'])

    def test_ai_chat_assistant_with_memory(self):
        self.client_session.login(username='freelancer_bob', password='password123')
        # First turn
        response = self.client_session.post(
            '/api/ai/chat/',
            data={'message': 'Which skills should I learn next to win higher paying gigs?'},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('reply', data['data'])
        conv_id = data['data']['conversation_id']

        # Second turn in same conversation
        response2 = self.client_session.post(
            '/api/ai/chat/',
            data={'message': 'Give me a 1-week study plan for that.', 'conversation_id': conv_id},
            content_type='application/json'
        )
        self.assertEqual(response2.status_code, 200)
        data2 = response2.json()
        self.assertTrue(data2['success'])
        self.assertEqual(data2['data']['conversation_id'], conv_id)
