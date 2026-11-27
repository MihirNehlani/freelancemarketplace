import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from .models import Message, are_users_connected

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]

        # Check authentication
        if not self.user.is_authenticated:
            await self.close()
            return

        self.user_group_name = f'user_{self.user.id}'

        # Join own user group
        await self.channel_layer.group_add(
            self.user_group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        # Leave user group
        if hasattr(self, 'user_group_name'):
            await self.channel_layer.group_discard(
                self.user_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message = data.get('message', '').strip()
            recipient_id = data.get('recipient_id')

            if not message or not recipient_id:
                return

            # Save message to database (validates permissions)
            msg_obj = await self.save_message(recipient_id, message)

            if msg_obj:
                from django.utils import timezone
                local_time = timezone.localtime(msg_obj.timestamp)
                time_str = local_time.strftime("%I:%M %p")

                # Payload to broadcast
                payload = {
                    'type': 'chat_message',
                    'message': message,
                    'sender_id': self.user.id,
                    'sender_username': self.user.username,
                    'sender_role': getattr(self.user, 'role', ''),
                    'recipient_id': int(recipient_id),
                    'time': time_str,
                    'file_url': None,
                    'file_name': None,
                }

                # Send to sender's group (synced across open tabs/devices)
                await self.channel_layer.group_send(
                    f'user_{self.user.id}',
                    payload
                )

                # Send to recipient's group (real-time notification delivery)
                await self.channel_layer.group_send(
                    f'user_{recipient_id}',
                    payload
                )
            else:
                await self.send(text_data=json.dumps({
                    'type': 'chat_error',
                    'message': 'You must be connected with this user to send messages.'
                }))
        except Exception as e:
            print("WebSocket receive error:", e)

    # Receive message from user group
    async def chat_message(self, event):
        # Send message to WebSocket client
        await self.send(text_data=json.dumps({
            'message': event['message'],
            'message_type': event.get('message_type', 'text'),
            'meeting': event.get('meeting'),
            'sender_id': event['sender_id'],
            'sender_username': event['sender_username'],
            'sender_role': event['sender_role'],
            'recipient_id': event['recipient_id'],
            'time': event['time'],
            'file_url': event.get('file_url'),
            'file_name': event.get('file_name'),
        }))

    @database_sync_to_async
    def save_message(self, recipient_id, content):
        try:
            recipient = User.objects.get(id=recipient_id)
            if not are_users_connected(self.user, recipient):
                return None
            return Message.objects.create(
                sender=self.user,
                recipient=recipient,
                content=content
            )
        except User.DoesNotExist:
            return None
