from django.urls import path
from . import views

app_name = 'ai'

urlpatterns = [
    # Assistant Chat
    path('chat/', views.ai_chat_view, name='chat'),

    # Project Matching
    path('project-match/', views.project_match_view, name='project_match'),
    path('projects/<int:project_id>/match/', views.project_match_view, name='project_match_by_id'),

    # Project Deep Analyzer
    path('project-analyze/', views.project_analyze_view, name='project_analyze'),
    path('projects/<int:project_id>/analyze/', views.project_analyze_view, name='project_analyze_by_id'),

    # Proposal Generation & Improvement
    path('generate-proposal/', views.generate_proposal_view, name='generate_proposal'),
    path('proposals/generate/', views.generate_proposal_view, name='proposals_generate'),
    path('improve-proposal/', views.improve_proposal_view, name='improve_proposal'),
    path('proposals/improve/', views.improve_proposal_view, name='proposals_improve'),

    # Profile Headline & Bio Builder
    path('generate-profile/', views.generate_profile_view, name='generate_profile'),
    path('improve-profile/', views.generate_profile_view, name='improve_profile'),
    path('profile/generate/', views.generate_profile_view, name='profile_generate'),

    # Skill Gap Analyzer & Learning Roadmap
    path('skill-gap/', views.skill_gap_view, name='skill_gap'),
    path('skills/gap/', views.skill_gap_view, name='skills_gap'),

    # Pricing & Bid Assistant
    path('pricing/', views.pricing_assistant_view, name='pricing'),
    path('pricing/estimate/', views.pricing_assistant_view, name='pricing_estimate'),

    # Interview Prep & Simulator
    path('interview/', views.interview_prep_view, name='interview'),
    path('interview/<int:project_id>/questions/', views.interview_prep_view, name='interview_questions_by_id'),
    path('interview/evaluate/', views.interview_prep_view, name='interview_evaluate'),

    # Portfolio Completeness Audit
    path('portfolio-analysis/', views.portfolio_analysis_view, name='portfolio_analysis'),
    path('portfolio/audit/', views.portfolio_analysis_view, name='portfolio_audit'),

    # Dashboard Insights
    path('dashboard-insights/', views.dashboard_insights_view, name='dashboard_insights'),

    # Session Memory Conversations
    path('conversations/', views.list_conversations_view, name='list_conversations'),
    path('conversations/<int:conversation_id>/', views.conversation_detail_view, name='conversation_detail'),
]

