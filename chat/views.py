import os
import json
from pathlib import Path
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth import get_user_model
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Message, ConnectionRequest, are_users_connected

User = get_user_model()


@login_required
def get_chat_history(request, contact_id):
    contact = get_object_or_404(User, id=contact_id)

    # Permission check: Only connected users can access the private conversation
    if not are_users_connected(request.user, contact):
        return JsonResponse({
            'status': 'error',
            'message': 'You must have an accepted connection to view messages with this user.'
        }, status=403)

    # Query all messages between current user and the selected contact
    messages = Message.objects.filter(
        Q(sender=request.user, recipient=contact) |
        Q(sender=contact, recipient=request.user)
    ).select_related('sender', 'recipient', 'meeting', 'meeting__project').order_by('timestamp')

    message_list = []
    for msg in messages:
        local_time = timezone.localtime(msg.timestamp)
        time_str = local_time.strftime("%I:%M %p")

        # Determine sender display name
        if msg.sender.id == request.user.id:
            sender_display = "Client" if getattr(request.user, 'role', '') == "client" else "Me"
        else:
            if getattr(msg.sender, 'role', '') == "client":
                sender_display = f"{msg.sender.first_name} {msg.sender.last_name}".strip() or msg.sender.username
            else:
                sender_display = f"{msg.sender.first_name} {msg.sender.last_name}".strip() or msg.sender.username

        file_url = msg.file.url if msg.file else None
        file_name = Path(msg.file.name).name if msg.file else None

        meeting_data = None
        if msg.meeting:
            m = msg.meeting
            can_join, join_msg, _ = m.check_joinability(request.user)
            meeting_data = {
                'id': str(m.id),
                'meeting_code': m.meeting_code,
                'title': m.title,
                'project_id': m.project_id,
                'project_title': m.project.title,
                'scheduled_date': m.scheduled_date.strftime('%d %B %Y') if m.scheduled_date else '',
                'scheduled_time': m.scheduled_time.strftime('%I:%M %p') if m.scheduled_time else '',
                'duration_minutes': m.duration_minutes,
                'status': m.status,
                'status_display': m.get_status_display(),
                'url': f"/meetings/{m.id}/",
                'is_joinable': can_join,
                'join_message': join_msg,
            }

        message_list.append({
            'id': msg.id,
            'sender_id': msg.sender.id,
            'sender_username': msg.sender.username,
            'sender_display': sender_display,
            'sender_role': getattr(msg.sender, 'role', ''),
            'content': msg.content,
            'message_type': getattr(msg, 'message_type', 'text'),
            'meeting': meeting_data,
            'time': time_str,
            'file_url': file_url,
            'file_name': file_name
        })

    return JsonResponse({
        'status': 'success',
        'messages': message_list
    })


@login_required
def upload_attachment(request):
    if request.method == 'POST' and request.FILES.get('file'):
        recipient_id = request.POST.get('recipient_id')
        file_obj = request.FILES.get('file')

        if not recipient_id:
            return JsonResponse({'status': 'error', 'message': 'No recipient specified.'}, status=400)

        recipient = get_object_or_404(User, id=recipient_id)

        # Permission check
        if not are_users_connected(request.user, recipient):
            return JsonResponse({
                'status': 'error',
                'message': 'You must have an accepted connection to send attachments.'
            }, status=403)

        # Save message with file
        msg_obj = Message.objects.create(
            sender=request.user,
            recipient=recipient,
            content=file_obj.name,
            file=file_obj
        )

        # Get timestamp
        local_time = timezone.localtime(msg_obj.timestamp)
        time_str = local_time.strftime("%I:%M %p")
        file_name = Path(msg_obj.file.name).name
        file_url = msg_obj.file.url

        # Broadcast message via Channels
        channel_layer = get_channel_layer()
        payload = {
            'type': 'chat_message',
            'message': msg_obj.content,
            'sender_id': request.user.id,
            'sender_username': request.user.username,
            'sender_role': getattr(request.user, 'role', ''),
            'recipient_id': recipient.id,
            'time': time_str,
            'file_url': file_url,
            'file_name': file_name
        }

        # Send to both sender and recipient groups
        async_to_sync(channel_layer.group_send)(f'user_{request.user.id}', payload)
        async_to_sync(channel_layer.group_send)(f'user_{recipient.id}', payload)

        return JsonResponse({
            'status': 'success',
            'message': {
                'sender_id': request.user.id,
                'sender_username': request.user.username,
                'content': msg_obj.content,
                'file_url': file_url,
                'file_name': file_name,
                'time': time_str
            }
        })

    return JsonResponse({'status': 'error', 'message': 'Invalid request.'}, status=400)


# ==========================================
# CLIENT <-> FREELANCER CONNECTION REQUESTS
# ==========================================

@login_required
@require_POST
def send_connection_request(request):
    """
    Client sends a connection request to a Freelancer.
    """
    if request.user.role != 'client' and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Only clients can send connection requests.'}, status=403)

    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except Exception:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON body.'}, status=400)
    else:
        data = request.POST

    target_username = (data.get('username') or data.get('freelancer_username') or '').strip()
    freelancer_id = data.get('freelancer_id')

    if target_username:
        freelancer = get_object_or_404(User, username=target_username)
    elif freelancer_id:
        freelancer = get_object_or_404(User, id=freelancer_id)
    else:
        return JsonResponse({'status': 'error', 'message': 'Freelancer target is required.'}, status=400)

    if freelancer.role != 'freelancer' and not freelancer.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Target user is not a freelancer.'}, status=400)

    if freelancer.id == request.user.id:
        return JsonResponse({'status': 'error', 'message': 'You cannot send a connection request to yourself.'}, status=400)

    existing = ConnectionRequest.objects.filter(client=request.user, freelancer=freelancer).first()

    if existing:
        if existing.status == 'pending':
            return JsonResponse({
                'status': 'warning',
                'connection_status': 'pending',
                'message': 'Connection request is already pending.'
            })
        elif existing.status == 'accepted':
            return JsonResponse({
                'status': 'info',
                'connection_status': 'accepted',
                'message': 'You are already connected with this freelancer.'
            })
        elif existing.status == 'declined':
            # Re-open the request
            existing.status = 'pending'
            existing.save()
            return JsonResponse({
                'status': 'success',
                'connection_status': 'pending',
                'request_id': existing.id,
                'message': 'Connection request sent successfully.'
            })

    connection = ConnectionRequest.objects.create(
        client=request.user,
        freelancer=freelancer,
        status='pending'
    )

    return JsonResponse({
        'status': 'success',
        'connection_status': 'pending',
        'request_id': connection.id,
        'message': 'Connection request sent successfully.'
    })


@login_required
@require_POST
def accept_connection_request(request, request_id):
    """
    Freelancer accepts incoming connection request.
    """
    connection = get_object_or_404(ConnectionRequest, id=request_id)

    if connection.freelancer != request.user and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)

    connection.status = 'accepted'
    connection.save()

    client_display = connection.client.get_full_name() or connection.client.username
    return JsonResponse({
        'status': 'success',
        'connection_status': 'accepted',
        'message': f'You are now connected with {client_display}. Messages are now unlocked!',
        'client_id': connection.client.id,
        'client_username': connection.client.username
    })


@login_required
@require_POST
def decline_connection_request(request, request_id):
    """
    Freelancer declines incoming connection request.
    """
    connection = get_object_or_404(ConnectionRequest, id=request_id)

    if connection.freelancer != request.user and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)

    connection.status = 'declined'
    connection.save()

    return JsonResponse({
        'status': 'success',
        'connection_status': 'declined',
        'message': 'Connection request declined.'
    })


@login_required
def get_connection_status(request, username):
    """
    Check current connection status with a target username.
    """
    target = get_object_or_404(User, username=username)
    conn = ConnectionRequest.objects.filter(
        (Q(client=request.user, freelancer=target) | Q(client=target, freelancer=request.user))
    ).first()

    if not conn:
        return JsonResponse({
            'status': 'success',
            'connection_status': 'none',
            'is_sender': False,
            'request_id': None
        })

    return JsonResponse({
        'status': 'success',
        'connection_status': conn.status,
        'is_sender': conn.client == request.user,
        'request_id': conn.id
    })


@login_required
def get_pending_connections(request):
    """
    Get pending incoming connection requests for freelancer.
    """
    if request.user.role != 'freelancer' and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)

    requests = ConnectionRequest.objects.filter(
        freelancer=request.user,
        status='pending'
    ).select_related('client', 'client__client_profile')

    data = []
    for req in requests:
        client_profile = getattr(req.client, 'client_profile', None)
        avatar_url = req.client.profile_picture.url if req.client.profile_picture else None
        data.append({
            'id': req.id,
            'client_id': req.client.id,
            'client_username': req.client.username,
            'client_name': req.client.get_full_name() or req.client.username,
            'client': {
                'id': req.client.id,
                'username': req.client.username,
                'name': req.client.get_full_name() or req.client.username,
            },
            'avatar_url': avatar_url,
            'company_name': client_profile.company_name if client_profile else '',
            'job_title': client_profile.job_title if client_profile else '',
            'location': f"{client_profile.city}, {client_profile.country}" if (client_profile and client_profile.city and client_profile.country) else '',
            'created_at': req.created_at.strftime('%b %d, %Y')
        })

    return JsonResponse({
        'status': 'success',
        'count': len(data),
        'requests': data,
        'pending_requests': data
    })
