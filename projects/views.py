import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
from .models import Project, ProjectMilestone


@login_required
@require_POST
def create_project(request):
    if request.user.role != 'client' and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Only clients can post projects.'}, status=403)

    # Support JSON payload or Form data
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON data.'}, status=400)
    else:
        data = request.POST

    title = data.get('title', '').strip()
    category = data.get('category', 'Web Development').strip()
    duration = data.get('duration', '1 to 3 months').strip()
    description = data.get('description', '').strip()
    skills_required = data.get('skills_required', '').strip()
    payment_model = data.get('payment_model', 'Fixed-Price Milestones').strip()
    budget_raw = data.get('budget', '0')

    if not title:
        return JsonResponse({'status': 'error', 'message': 'Project title is required.'}, status=400)
    if not description:
        return JsonResponse({'status': 'error', 'message': 'Project description is required.'}, status=400)

    try:
        budget = float(budget_raw)
    except (ValueError, TypeError):
        budget = 0.0

    project = Project.objects.create(
        client=request.user,
        title=title,
        category=category,
        duration=duration,
        description=description,
        skills_required=skills_required,
        payment_model=payment_model,
        budget=budget,
        status='open'
    )

    # Process milestones if provided
    milestones_data = data.get('milestones', [])
    if isinstance(milestones_data, list):
        for m in milestones_data:
            m_title = m.get('title', '').strip() if isinstance(m, dict) else ''
            m_amount_raw = m.get('amount', 0) if isinstance(m, dict) else 0
            if m_title:
                try:
                    m_amount = float(m_amount_raw)
                except (ValueError, TypeError):
                    m_amount = 0.0
                ProjectMilestone.objects.create(
                    project=project,
                    title=m_title,
                    amount=m_amount
                )

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json' or 'application/json' in request.headers.get('Accept', ''):
        return JsonResponse({
            'status': 'success',
            'message': 'Project posted successfully!',
            'project': {
                'id': project.id,
                'title': project.title,
                'category': project.category,
                'duration': project.duration,
                'description': project.description,
                'skills_required': project.skills_required,
                'skills_list': project.skills_list,
                'payment_model': project.payment_model,
                'budget': float(project.budget),
                'status': project.status,
                'status_display': project.get_status_display(),
                'proposals_count': 0,
                'created_at': project.created_at.strftime('%b %d, %Y'),
                'client_name': project.client.get_full_name() or project.client.username,
            }
        })

    return redirect('client_dashboard')


@login_required
@require_GET
def get_projects_api(request):
    """API endpoint to get open projects for freelancers to browse."""
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()

    projects = Project.objects.filter(status='open')

    if query:
        projects = projects.filter(title__icontains=query) | projects.filter(description__icontains=query) | projects.filter(skills_required__icontains=query)
        projects = projects.distinct()

    if category and category != 'All Fields' and category != 'All':
        projects = projects.filter(category__icontains=category)

    # Check which projects current freelancer has already bid on
    user_bid_project_ids = set()
    if request.user.role == 'freelancer' or request.user.is_superuser:
        user_bid_project_ids = set(request.user.proposals.values_list('project_id', flat=True))

    data = []
    for p in projects:
        data.append({
            'id': p.id,
            'title': p.title,
            'category': p.category,
            'duration': p.duration,
            'description': p.description,
            'skills_list': p.skills_list,
            'payment_model': p.payment_model,
            'budget': float(p.budget),
            'proposals_count': p.proposals.count(),
            'created_at': p.created_at.strftime('%b %d, %Y'),
            'client_username': p.client.username,
            'has_bid': p.id in user_bid_project_ids
        })

    return JsonResponse({'status': 'success', 'projects': data})


@login_required
@require_GET
def get_project_proposals(request, project_id):
    """Client view to see proposals/bids for their project."""
    project = get_object_or_404(Project, id=project_id)
    if project.client != request.user and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)

    proposals = project.proposals.select_related('freelancer').all()
    data = []
    for prop in proposals:
        data.append({
            'id': prop.id,
            'freelancer_username': prop.freelancer.username,
            'freelancer_email': prop.freelancer.email,
            'bid_amount': float(prop.bid_amount),
            'estimated_timeline': prop.estimated_timeline,
            'pitch': prop.pitch,
            'status': prop.status,
            'status_display': prop.get_status_display(),
            'created_at': prop.created_at.strftime('%b %d, %Y'),
        })

    return JsonResponse({'status': 'success', 'project_title': project.title, 'proposals': data})
