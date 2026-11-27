import json
import logging
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from projects.models import Project
from ai.models import AIConversation, AIMessage
from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context, format_project_context
from ai.services.project_matching import ProjectMatchingService
from ai.services.project_analyzer import ProjectAnalyzerService
from ai.services.proposal_generator import ProposalGeneratorService
from ai.services.profile_generator import ProfileGeneratorService
from ai.services.skill_gap_analyzer import SkillGapAnalyzerService
from ai.services.pricing_assistant import PricingAssistantService
from ai.services.interview_generator import InterviewGeneratorService
from ai.services.portfolio_analyzer import PortfolioAnalyzerService
from ai.services.dashboard_insights import DashboardInsightsService
from ai.serializers import AIConversationSerializer

logger = logging.getLogger(__name__)


def get_request_data(request):
    """
    Safely extract parameters across JSON body, DRF request.data, POST, and GET query parameters.
    """
    data = {}
    if hasattr(request, 'data') and isinstance(request.data, dict) and request.data:
        data.update(request.data)
    elif request.content_type == 'application/json' and request.body:
        try:
            parsed = json.loads(request.body.decode('utf-8'))
            if isinstance(parsed, dict):
                data.update(parsed)
        except Exception as e:
            logger.debug(f"JSON parsing error: {e}")
    if hasattr(request, 'POST') and request.POST:
        data.update(request.POST.dict())
    if hasattr(request, 'GET') and request.GET:
        for k, v in request.GET.items():
            if k not in data:
                data[k] = v
    return data


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ai_chat_view(request):
    """
    Context-aware AI Assistant for freelancers with conversational memory.
    """
    data = get_request_data(request)
    message_text = data.get('message', '').strip()
    conversation_id = data.get('conversation_id')

    if not message_text:
        return Response({'success': False, 'status': 'error', 'message': 'Message text is required.'}, status=status.HTTP_400_BAD_REQUEST)

    freelancer = request.user

    # Fetch or create conversation session
    if conversation_id:
        conversation = AIConversation.objects.filter(id=conversation_id, user=freelancer).first()
        if not conversation:
            conversation = AIConversation.objects.create(user=freelancer, title=message_text[:40])
    else:
        conversation = AIConversation.objects.create(user=freelancer, title=message_text[:40])

    # Save incoming user message
    AIMessage.objects.create(
        conversation=conversation,
        role='user',
        content=message_text
    )

    # Fetch recent history
    history = conversation.messages.order_by('-created_at')[:8]
    history_list = list(reversed(history))

    freelancer_ctx = format_freelancer_context(freelancer)
    system_instruction = (
        "You are Apex AI, the intelligent pair-programming, freelance career coach, and marketplace co-pilot on ApexLancer.AI.\n"
        f"You are directly assisting the authenticated freelancer:\n{freelancer_ctx}\n\n"
        "GUIDELINES:\n"
        "1. Always use the freelancer's actual skills, experiences, and platform data from the context above.\n"
        "2. Do NOT invent fake projects, clients, or technologies that are not listed.\n"
        "3. If they ask to find projects, suggest specific skills to improve, draft a proposal, or prepare for an interview, provide direct, actionable, step-by-step assistance.\n"
        "4. Format your responses with clean Markdown (bold keywords, bullet points, headers, and code snippets when relevant).\n"
        "5. Be concise, encouraging, professional, and practical."
    )

    # Build prompt with history
    conversation_context_parts = []
    for msg in history_list[:-1]:
        conversation_context_parts.append(f"[{msg.role.upper()}]: {msg.content}")
    conversation_context_parts.append(f"[USER]: {message_text}")
    full_prompt = "\n".join(conversation_context_parts)

    ai_reply = GeminiClient.generate_text(
        prompt=full_prompt,
        system_instruction=system_instruction,
        temperature=0.7,
        max_tokens=1200,
        user=freelancer,
        feature='chat_assistant'
    )

    if not ai_reply:
        name = freelancer.first_name or freelancer.username
        ai_reply = (
            f"Hello @{name}! I reviewed your query regarding \"{message_text}\". "
            "I'm here to assist you with finding matching gigs, optimizing your milestone proposals, analyzing project requirements, and preparing for client technical interviews."
        )

    # Save model message to DB
    AIMessage.objects.create(
        conversation=conversation,
        role='assistant',
        content=ai_reply
    )

    return Response({
        'success': True,
        'status': 'success',
        'reply': ai_reply,
        'conversation_id': conversation.id,
        'conversation_title': conversation.title,
        'data': {
            'reply': ai_reply,
            'conversation_id': conversation.id,
            'conversation_title': conversation.title
        }
    })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def project_match_view(request, project_id=None):
    """
    Calculate match percentage and skill alignment for a project.
    """
    if not project_id:
        data = get_request_data(request)
        project_id = data.get('project_id')

    if not project_id:
        logger.warning(f"project_match_view missing project_id from user {request.user.id}")
        return Response({'success': False, 'status': 'error', 'message': 'Unable to calculate match. Please select a valid project.'}, status=status.HTTP_400_BAD_REQUEST)

    project = get_object_or_404(Project, id=project_id)
    match_result = ProjectMatchingService.match_project(request.user, project)

    return Response({
        'success': True,
        'status': 'success',
        'match_percentage': match_result.get('match_percentage'),
        'matched_skills': match_result.get('matched_skills'),
        'missing_skills': match_result.get('missing_skills'),
        'reason': match_result.get('reason'),
        'data': match_result
    })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def project_analyze_view(request, project_id=None):
    """
    Deep technical breakdown and risk audit for a project.
    """
    if not project_id:
        data = get_request_data(request)
        project_id = data.get('project_id')

    if not project_id:
        logger.warning(f"project_analyze_view missing project_id from user {request.user.id}")
        return Response({'success': False, 'status': 'error', 'message': 'Unable to analyze project. Please select a valid project.'}, status=status.HTTP_400_BAD_REQUEST)

    project = get_object_or_404(Project, id=project_id)
    analysis = ProjectAnalyzerService.analyze_project(request.user, project)

    return Response({
        'success': True,
        'status': 'success',
        'analysis': analysis,
        'data': analysis
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_proposal_view(request):
    """
    Generate a tailored proposal pitch for a project based on real profile data.
    """
    data = get_request_data(request)
    project_id = data.get('project_id')
    custom_instructions = data.get('custom_instructions', '')

    if not project_id:
        logger.warning(f"generate_proposal_view missing project_id from user {request.user.id}")
        return Response({'success': False, 'status': 'error', 'message': 'Unable to generate suggestions. Please try again.'}, status=status.HTTP_400_BAD_REQUEST)

    project = get_object_or_404(Project, id=project_id)
    proposal_data = ProposalGeneratorService.generate_proposal(
        freelancer=request.user,
        project=project,
        custom_instructions=custom_instructions
    )

    return Response({
        'success': True,
        'status': 'success',
        'proposal': proposal_data,
        'pitch': proposal_data.get('pitch'),
        'data': proposal_data
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def improve_proposal_view(request):
    """
    Refine, shorten, or professionalize an existing proposal draft.
    """
    data = get_request_data(request)
    project_id = data.get('project_id')
    pitch = data.get('pitch') or data.get('draft_text', '').strip()
    mode = data.get('mode', 'improve') # improve, shorten, professional

    if not pitch:
        logger.warning(f"improve_proposal_view empty proposal text from user {request.user.id}")
        return Response({
            'success': False,
            'status': 'error',
            'message': 'Please write or generate a proposal first.',
            'error': 'Please write or generate a proposal first.'
        }, status=status.HTTP_400_BAD_REQUEST)

    project = None
    if project_id:
        try:
            project = Project.objects.filter(id=project_id).first()
        except Exception:
            project = None

    improved_data = ProposalGeneratorService.improve_proposal(
        freelancer=request.user,
        project=project,
        existing_pitch=pitch,
        mode=mode
    )

    return Response({
        'success': True,
        'status': 'success',
        'improved_pitch': improved_data.get('improved_pitch'),
        'data': improved_data
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_profile_view(request):
    """
    Generate professional headline or bio for freelancer profile without hallucination.
    """
    data = get_request_data(request)
    target_action = data.get('target_action') or data.get('action', 'bio') # bio, enhance_bio, headline, title

    if target_action == 'title':
        target_action = 'headline'

    profile_content = ProfileGeneratorService.generate_profile_content(
        freelancer=request.user,
        target_action=target_action
    )

    return Response({
        'success': True,
        'status': 'success',
        'bio': profile_content.get('bio'),
        'headline': profile_content.get('headline'),
        'data': profile_content
    })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def skill_gap_view(request):
    """
    Compare freelancer skills against active marketplace gigs and generate a learning roadmap.
    """
    gap_analysis = SkillGapAnalyzerService.analyze_skill_gap(request.user)

    return Response({
        'success': True,
        'status': 'success',
        'skill_analysis': gap_analysis,
        'data': gap_analysis
    })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def pricing_assistant_view(request):
    """
    Analyze effort and recommend suggested bid range.
    """
    data = get_request_data(request)
    project_id = data.get('project_id')

    if not project_id:
        logger.warning(f"pricing_assistant_view missing project_id from user {request.user.id}")
        return Response({'success': False, 'status': 'error', 'message': 'Unable to generate suggestions. Please try again.'}, status=status.HTTP_400_BAD_REQUEST)

    project = get_object_or_404(Project, id=project_id)
    pricing = PricingAssistantService.get_pricing_estimate(request.user, project)

    suggested_bid = pricing.get('suggested_bid', pricing.get('recommended_bid'))
    suggested_timeline = pricing.get('suggested_timeline', pricing.get('estimated_timeline', '2 to 4 weeks'))

    return Response({
        'success': True,
        'status': 'success',
        'suggested_bid': suggested_bid,
        'suggested_timeline': suggested_timeline,
        'rationale': pricing.get('rationale'),
        'pricing_strategy': pricing,
        'data': pricing
    })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def interview_prep_view(request, project_id=None):
    """
    Generate project mock interview questions or evaluate answers.
    """
    data = get_request_data(request) if request.method == 'POST' else {}
    if not project_id:
        project_id = data.get('project_id')

    action = data.get('action', 'generate_questions') # generate_questions, evaluate_answer

    if not project_id:
        logger.warning(f"interview_prep_view missing project_id from user {request.user.id}")
        return Response({'success': False, 'status': 'error', 'message': 'Unable to prepare interview. Please select a valid project.'}, status=status.HTTP_400_BAD_REQUEST)

    project = get_object_or_404(Project, id=project_id)

    if action == 'evaluate_answer' or 'question' in data or 'question_text' in data:
        question_text = (data.get('question_text') or data.get('question', '')).strip()
        answer_text = (data.get('answer_text') or data.get('user_answer', '')).strip()
        if not question_text or not answer_text:
            return Response({'success': False, 'status': 'error', 'message': 'question and user_answer are required for evaluation.'}, status=status.HTTP_400_BAD_REQUEST)

        evaluation = InterviewGeneratorService.evaluate_interview_answer(
            freelancer=request.user,
            project=project,
            question_text=question_text,
            answer_text=answer_text
        )
        return Response({'success': True, 'status': 'success', 'evaluation': evaluation, 'data': evaluation})
    else:
        questions = InterviewGeneratorService.generate_interview_prep(
            freelancer=request.user,
            project=project
        )
        return Response({'success': True, 'status': 'success', 'questions': questions.get('questions', []), 'data': questions})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def portfolio_analysis_view(request):
    """
    Audit freelancer's portfolio completeness and presentation.
    """
    audit = PortfolioAnalyzerService.analyze_portfolio(request.user)

    return Response({
        'success': True,
        'status': 'success',
        'audit': audit,
        'data': audit
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_insights_view(request):
    """
    Actionable insights for the Freelancer Dashboard.
    """
    insights = DashboardInsightsService.get_freelancer_insights(request.user)

    return Response({
        'success': True,
        'data': {
            'insights': insights
        }
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_conversations_view(request):
    """
    List AI assistant conversations for authenticated freelancer.
    """
    conversations = AIConversation.objects.filter(user=request.user).order_by('-updated_at')[:20]
    serializer = AIConversationSerializer(conversations, many=True)

    return Response({
        'success': True,
        'data': serializer.data
    })


@api_view(['GET', 'DELETE'])
@permission_classes([IsAuthenticated])
def conversation_detail_view(request, conversation_id):
    """
    Retrieve or delete specific AI conversation session.
    """
    conversation = get_object_or_404(AIConversation, id=conversation_id, user=request.user)

    if request.method == 'DELETE':
        conversation.delete()
        return Response({'success': True, 'message': 'Conversation deleted.'})

    serializer = AIConversationSerializer(conversation)
    return Response({
        'success': True,
        'data': serializer.data
    })
