import json
import uuid
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from .models import Meeting


class MeetingConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for WebRTC signaling in 2-person client <-> freelancer meetings.
    Handles user presence, SDP offer/answer exchange, ICE candidates, and media state sync.
    """

    async def connect(self):
        self.user = self.scope.get("user")
        self.meeting_id_raw = self.scope["url_route"]["kwargs"].get("meeting_id")

        # 1. Require authentication
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        # 2. Validate UUID format
        try:
            self.meeting_id = uuid.UUID(str(self.meeting_id_raw))
        except (ValueError, TypeError):
            await self.close(code=4004)
            return

        # 3. Check meeting existence and user authorization
        auth_result = await self.check_meeting_and_auth(self.meeting_id, self.user)
        if not auth_result["ok"]:
            # Close with custom error or code
            await self.close(code=auth_result["code"])
            return

        self.meeting = auth_result["meeting"]
        self.room_group_name = f"meeting_{self.meeting_id}"

        # 4. Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        # 5. Broadcast to room that this participant joined
        display_name = self.user.get_full_name() or self.user.username
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "user_joined",
                "user_id": self.user.id,
                "username": self.user.username,
                "display_name": display_name,
                "role": getattr(self.user, "role", "participant"),
            }
        )

    async def disconnect(self, close_code):
        if hasattr(self, "room_group_name"):
            # Broadcast participant left
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "user_left",
                    "user_id": self.user.id,
                    "username": self.user.username,
                }
            )

            # Leave group
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except Exception:
            return

        msg_type = data.get("type")
        sender_id = self.user.id

        if msg_type in ["ready", "offer", "answer", "ice_candidate", "media_state", "chat_message"]:
            # Forward signaling data to the other participant in room
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "signal_forward",
                    "sender_id": sender_id,
                    "payload": data,
                }
            )
        elif msg_type == "leave":
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "user_left",
                    "user_id": self.user.id,
                    "username": self.user.username,
                }
            )
        elif msg_type == "end_meeting":
            await self.mark_meeting_ended(self.meeting_id)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "meeting_ended",
                    "ended_by": self.user.username,
                }
            )

    # -------------------------------------------------------------
    # Channel Layer Handlers
    # -------------------------------------------------------------

    async def signal_forward(self, event):
        """Forward signaling message only if recipient is not the original sender."""
        if event["sender_id"] != self.user.id:
            await self.send(text_data=json.dumps(event["payload"]))

    async def user_joined(self, event):
        """Notify client when any participant (including other peer) joins."""
        await self.send(text_data=json.dumps({
            "type": "user_joined",
            "user_id": event["user_id"],
            "username": event["username"],
            "display_name": event.get("display_name", event["username"]),
            "role": event.get("role", ""),
            "is_self": (event["user_id"] == self.user.id),
        }))

    async def user_left(self, event):
        """Notify client when a participant leaves."""
        if event["user_id"] != self.user.id:
            await self.send(text_data=json.dumps({
                "type": "user_left",
                "user_id": event["user_id"],
                "username": event["username"],
            }))

    async def meeting_ended(self, event):
        """Notify client when meeting has officially concluded."""
        await self.send(text_data=json.dumps({
            "type": "meeting_ended",
            "ended_by": event.get("ended_by", "Host"),
        }))

    # -------------------------------------------------------------
    # Database helper operations
    # -------------------------------------------------------------

    @database_sync_to_async
    def check_meeting_and_auth(self, meeting_id, user):
        try:
            meeting = Meeting.objects.select_related("project", "project__client", "created_by", "participant").get(id=meeting_id)
        except Meeting.DoesNotExist:
            return {"ok": False, "code": 4004}

        if not meeting.is_user_authorized(user):
            return {"ok": False, "code": 4003}

        if meeting.status in ["cancelled", "ended"]:
            return {"ok": False, "code": 4005}

        # Transition scheduled -> active on first participant entry
        if meeting.status == "scheduled":
            meeting.status = "active"
            if not meeting.started_at:
                meeting.started_at = timezone.now()
            meeting.save(update_fields=["status", "started_at"])

        return {"ok": True, "meeting": meeting}

    @database_sync_to_async
    def mark_meeting_ended(self, meeting_id):
        try:
            meeting = Meeting.objects.get(id=meeting_id)
            meeting.status = "ended"
            meeting.ended_at = timezone.now()
            meeting.save(update_fields=["status", "ended_at"])
        except Meeting.DoesNotExist:
            pass
