import json
from datetime import datetime, date, time
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
from django.utils import timezone
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Q
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

from projects.models import Project
from proposals.models import Proposal
from chat.models import Message, are_users_connected
from .models import Meeting

User = get_user_model()


@login_required
@require_GET
def get_projects_for_contact(request):
    """
    Returns the project(s) shared between current user and the contact.
    Used by the Schedule Meeting modal to auto-populate the project selector.
    """
    contact_id = request.GET.get('contact_id')
    if not contact_id:
        return JsonResponse({'status': 'error', 'message': 'contact_id is required.'}, status=400)

    contact = get_object_or_404(User, id=contact_id)

    # Permission check: must be connected
    if not are_users_connected(request.user, contact):
        return JsonResponse({'status': 'error', 'message': 'Not connected with this user.'}, status=403)

    projects_data = []

    if request.user.role == 'client':
        # Projects posted by request.user where contact has proposals, or all open/in_progress projects of request.user
        client_projects = Project.objects.filter(client=request.user).exclude(status='closed')
        # Check which projects this freelancer specifically bid on
        bidded_project_ids = set(Proposal.objects.filter(freelancer=contact, project__client=request.user).values_list('project_id', flat=True))

        for p in client_projects:
            is_associated = p.id in bidded_project_ids
            projects_data.append({
                'id': p.id,
                'title': p.title,
                'status': p.status,
                'is_associated': is_associated
            })
        # Sort so associated projects come first
        projects_data.sort(key=lambda x: x['is_associated'], reverse=True)

    else:
        # Freelancer logged in, contact is client
        # Projects posted by contact where request.user has a proposal
        proposals = Proposal.objects.filter(freelancer=request.user, project__client=contact).select_related('project')
        for prop in proposals:
            projects_data.append({
                'id': prop.project.id,
                'title': prop.project.title,
                'status': prop.project.status,
                'is_associated': True
            })

    return JsonResponse({
        'status': 'success',
        'projects': projects_data,
        'contact': {
            'id': contact.id,
            'username': contact.username,
            'name': contact.get_full_name() or contact.username,
        }
    })


@login_required
@require_POST
def create_meeting(request):
    """
    Creates a new Meeting and places a meeting card message in the chat.
    Validates project authorization, date, time, and duration.
    """
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON data.'}, status=400)
    else:
        data = request.POST

    project_id = data.get('project_id')
    recipient_id = data.get('recipient_id')
    title = (data.get('title') or '').strip()
    date_str = (data.get('date') or '').strip()
    time_str = (data.get('time') or '').strip()
    duration_raw = data.get('duration', 30)
    is_instant = (data.get('is_instant') is True or 
                  str(data.get('is_instant', '')).lower() in ['true', '1'] or 
                  data.get('timing_type') == 'now')

    # Validations
    if not title:
        return JsonResponse({'status': 'error', 'message': 'Meeting title is required.'}, status=400)

    if not project_id:
        return JsonResponse({'status': 'error', 'message': 'Project selection is required.'}, status=400)

    try:
        duration_minutes = int(duration_raw)
        if duration_minutes <= 0:
            return JsonResponse({'status': 'error', 'message': 'Duration must be greater than zero.'}, status=400)
    except (ValueError, TypeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid duration format.'}, status=400)

    project = get_object_or_404(Project, id=project_id)

    # Authorization check: user must belong to the project
    is_client = (project.client_id == request.user.id)
    has_proposal = project.proposals.filter(freelancer=request.user).exists()
    is_authorized = is_client or has_proposal or getattr(request.user, 'is_superuser', False)

    if not is_authorized:
        return JsonResponse({'status': 'error', 'message': 'You do not have access to schedule meetings for this project.'}, status=403)

    recipient = None
    if recipient_id:
        recipient = get_object_or_404(User, id=recipient_id)
        if not are_users_connected(request.user, recipient):
            return JsonResponse({'status': 'error', 'message': 'You must be connected with the other participant.'}, status=403)
    else:
        # Fallback to the other project party
        if is_client:
            accepted_prop = project.proposals.filter(status='accepted').first()
            if accepted_prop:
                recipient = accepted_prop.freelancer
        else:
            recipient = project.client

    now_local = timezone.localtime()

    if is_instant:
        parsed_date = now_local.date()
        parsed_time = now_local.time()
        initial_status = 'active'
        started_at = timezone.now()
    else:
        if not date_str:
            return JsonResponse({'status': 'error', 'message': 'Scheduled date is required.'}, status=400)

        if not time_str:
            return JsonResponse({'status': 'error', 'message': 'Scheduled time is required.'}, status=400)

        # Parse date and time
        try:
            parsed_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            try:
                parsed_date = datetime.strptime(date_str, '%m/%d/%Y').date()
            except ValueError:
                return JsonResponse({'status': 'error', 'message': 'Invalid date format. Use YYYY-MM-DD.'}, status=400)

        try:
            if 'AM' in time_str.upper() or 'PM' in time_str.upper():
                parsed_time = datetime.strptime(time_str.strip().upper(), '%I:%M %p').time()
            else:
                parsed_time = datetime.strptime(time_str.strip(), '%H:%M').time()
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Invalid time format. Use HH:MM or HH:MM AM/PM.'}, status=400)

        initial_status = 'scheduled'
        started_at = None

    # Create the Meeting
    meeting = Meeting.objects.create(
        project=project,
        created_by=request.user,
        participant=recipient,
        title=title,
        scheduled_date=parsed_date,
        scheduled_time=parsed_time,
        duration_minutes=duration_minutes,
        status=initial_status,
        started_at=started_at
    )

    # Create chat message representing the meeting if recipient exists
    msg_obj = None
    if recipient:
        local_time_disp = meeting.scheduled_time.strftime('%I:%M %p')
        msg_prefix = "⚡ Live Meeting (Started Right Now)" if is_instant else "📹 Scheduled Meeting"
        msg_obj = Message.objects.create(
            sender=request.user,
            recipient=recipient,
            content=f"{msg_prefix}: {meeting.title} ({meeting.scheduled_date.strftime('%b %d, %Y')} at {local_time_disp})",
            message_type='meeting',
            meeting=meeting
        )

        # Broadcast via Channels to both users
        channel_layer = get_channel_layer()
        time_str_msg = timezone.localtime(msg_obj.timestamp).strftime("%I:%M %p")
        
        can_join, join_msg, _ = meeting.check_joinability(request.user)

        meeting_payload = {
            'id': str(meeting.id),
            'meeting_code': meeting.meeting_code,
            'title': meeting.title,
            'project_id': meeting.project_id,
            'project_title': meeting.project.title,
            'scheduled_date': meeting.scheduled_date.strftime('%d %B %Y'),
            'scheduled_time': meeting.scheduled_time.strftime('%I:%M %p'),
            'duration_minutes': meeting.duration_minutes,
            'status': meeting.status,
            'status_display': meeting.get_status_display(),
            'url': f"/meetings/{meeting.id}/",
            'is_joinable': can_join,
            'join_message': join_msg,
        }

        payload = {
            'type': 'chat_message',
            'message_type': 'meeting',
            'message': msg_obj.content,
            'meeting': meeting_payload,
            'sender_id': request.user.id,
            'sender_username': request.user.username,
            'sender_role': getattr(request.user, 'role', ''),
            'recipient_id': recipient.id,
            'time': time_str_msg,
            'file_url': None,
            'file_name': None,
        }

        async_to_sync(channel_layer.group_send)(f'user_{request.user.id}', payload)
        async_to_sync(channel_layer.group_send)(f'user_{recipient.id}', payload)

    return JsonResponse({
        'status': 'success',
        'message': 'Meeting created and card added to chat.',
        'meeting': {
            'id': str(meeting.id),
            'meeting_code': meeting.meeting_code,
            'title': meeting.title,
            'project_title': meeting.project.title,
            'scheduled_date': meeting.scheduled_date.strftime('%d %B %Y'),
            'scheduled_time': meeting.scheduled_time.strftime('%I:%M %p'),
            'duration_minutes': meeting.duration_minutes,
            'status': meeting.status,
            'is_instant': is_instant,
            'url': f"/meetings/{meeting.id}/",
        }
    })


@login_required
def meeting_room_view(request, meeting_id):
    """
    Renders the internal WebRTC meeting room page.
    Enforces authorization, schedule window, and state verification.
    """
    meeting = get_object_or_404(
        Meeting.objects.select_related('project', 'project__client', 'created_by', 'participant'),
        id=meeting_id
    )

    # Determine chat return URL
    other_user = meeting.other_participant_for(request.user)
    contact_param = f"&contact={other_user.id}" if other_user else ""
    if request.user.role == 'freelancer':
        chat_return_url = f"/dashboard/freelancer/?tab=messages{contact_param}"
    else:
        chat_return_url = f"/dashboard/client/?tab=messages{contact_param}"

    # 1. Authorization Check
    if not meeting.is_user_authorized(request.user):
        return render(request, 'meetings/meeting_notice.html', {
            'notice_title': 'Access Denied',
            'notice_badge': 'Unauthorized',
            'notice_badge_class': 'badge-danger',
            'notice_message': 'You are not authorized to access this private project meeting room.',
            'meeting': meeting,
            'chat_return_url': chat_return_url,
            'icon_class': 'bi-shield-lock-fill',
        }, status=403)

    # 2. Joinability & Schedule Window Check
    can_join, reason, code = meeting.check_joinability(request.user)

    if not can_join:
        if code == 'cancelled':
            return render(request, 'meetings/meeting_notice.html', {
                'notice_title': 'Meeting Cancelled',
                'notice_badge': 'Cancelled',
                'notice_badge_class': 'badge-danger',
                'notice_message': 'This meeting has been cancelled by the host.',
                'meeting': meeting,
                'chat_return_url': chat_return_url,
                'icon_class': 'bi-x-octagon-fill',
            })
        elif code == 'ended':
            return render(request, 'meetings/meeting_notice.html', {
                'notice_title': 'Meeting Ended',
                'notice_badge': 'Ended',
                'notice_badge_class': 'badge-secondary',
                'notice_message': 'This meeting has concluded.',
                'meeting': meeting,
                'chat_return_url': chat_return_url,
                'icon_class': 'bi-check-circle-fill',
            })
        elif code == 'too_early':
            return render(request, 'meetings/meeting_notice.html', {
                'notice_title': 'Meeting Not Started Yet',
                'notice_badge': 'Scheduled',
                'notice_badge_class': 'badge-info',
                'notice_message': reason,
                'meeting': meeting,
                'chat_return_url': chat_return_url,
                'icon_class': 'bi-clock-history',
                'can_refresh': True,
            })

    # Prepare WebRTC config
    ice_servers = getattr(settings, 'WEBRTC_ICE_SERVERS', [{'urls': 'stun:stun.l.google.com:19302'}])
    
    context = {
        'meeting': meeting,
        'project': meeting.project,
        'user': request.user,
        'other_user': other_user,
        'chat_return_url': chat_return_url,
        'ice_servers_json': json.dumps(ice_servers),
        'user_json': json.dumps({
            'id': request.user.id,
            'username': request.user.username,
            'display_name': request.user.get_full_name() or request.user.username,
            'role': getattr(request.user, 'role', 'participant'),
        }),
        'is_host': (request.user == meeting.created_by or request.user == meeting.project.client or request.user.is_superuser),
    }

    return render(request, 'meetings/meeting_room.html', context)


@login_required
@require_POST
def end_meeting(request, meeting_id):
    """
    Explicitly ends an active meeting.
    Allowed for meeting creator, project client, or participants.
    """
    meeting = get_object_or_404(Meeting, id=meeting_id)

    if not meeting.is_user_authorized(request.user):
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)

    meeting.status = 'ended'
    meeting.ended_at = timezone.now()
    meeting.save()

    # Broadcast meeting ended to WebSockets room
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'meeting_{meeting.id}',
        {
            'type': 'meeting_ended',
            'ended_by': request.user.username,
        }
    )

    return JsonResponse({
        'status': 'success',
        'message': 'Meeting ended successfully.'
    })
