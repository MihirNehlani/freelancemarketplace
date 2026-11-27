import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
from projects.models import Project
from .models import Proposal


@login_required
@require_POST
def submit_proposal(request):
    if request.user.role != 'freelancer' and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Only freelancers can submit proposals/bids.'}, status=403)

    from accounts.models import FreelancerProfile
    profile = getattr(request.user, 'freelancer_profile', None)
    if profile and not profile.onboarding_completed:
        return JsonResponse({'status': 'error', 'message': 'Please complete your onboarding profile setup before bidding.'}, status=403)

    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON data.'}, status=400)
    else:
        data = request.POST

    project_id = data.get('project_id')
    bid_amount_raw = data.get('bid_amount')
    estimated_timeline = data.get('estimated_timeline', '1 to 3 months').strip()
    pitch = data.get('pitch', '').strip()

    if not project_id:
        return JsonResponse({'status': 'error', 'message': 'Project ID is required.'}, status=400)
    
    project = get_object_or_404(Project, id=project_id)

    if project.status != 'open':
        return JsonResponse({'status': 'error', 'message': 'This project is no longer accepting bids.'}, status=400)

    if project.client == request.user:
        return JsonResponse({'status': 'error', 'message': 'You cannot bid on your own project.'}, status=400)

    if not pitch:
        return JsonResponse({'status': 'error', 'message': 'Proposal cover letter/pitch is required.'}, status=400)

    try:
        bid_amount = float(bid_amount_raw)
        if bid_amount <= 0:
            return JsonResponse({'status': 'error', 'message': 'Bid amount must be greater than 0.'}, status=400)
    except (ValueError, TypeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid bid amount format.'}, status=400)

    proposal, created = Proposal.objects.update_or_create(
        project=project,
        freelancer=request.user,
        defaults={
            'bid_amount': bid_amount,
            'estimated_timeline': estimated_timeline,
            'pitch': pitch,
            'status': 'pending'
        }
    )

    return JsonResponse({
        'status': 'success',
        'message': 'Proposal submitted successfully!' if created else 'Proposal updated successfully!',
        'proposal': {
            'id': proposal.id,
            'project_id': project.id,
            'project_title': project.title,
            'bid_amount': float(proposal.bid_amount),
            'estimated_timeline': proposal.estimated_timeline,
            'pitch': proposal.pitch,
            'status': proposal.status,
            'status_display': proposal.get_status_display(),
            'created_at': proposal.created_at.strftime('%b %d, %Y'),
        }
    })


@login_required
@require_POST
def update_proposal_status(request, proposal_id):
    proposal = get_object_or_404(Proposal, id=proposal_id)
    if proposal.project.client != request.user and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)

    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON data.'}, status=400)
    else:
        data = request.POST

    new_status = data.get('status')
    if new_status not in ['accepted', 'rejected', 'under_review', 'pending']:
        return JsonResponse({'status': 'error', 'message': 'Invalid status.'}, status=400)

    proposal.status = new_status
    proposal.save()

    if new_status == 'accepted':
        proposal.project.status = 'in_progress'
        proposal.project.save()

    return JsonResponse({
        'status': 'success',
        'message': f'Proposal marked as {new_status}.',
        'status_display': proposal.get_status_display()
    })
