from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/meeting/(?P<meeting_id>[0-9a-fA-F-]+)/$', consumers.MeetingConsumer.as_asgi()),
]
