from django.contrib import admin
from .models import Meeting


@admin.register(Meeting)
class MeetingAdmin(admin.ModelAdmin):
    list_display = (
        'meeting_code',
        'title',
        'project',
        'created_by',
        'participant',
        'scheduled_date',
        'scheduled_time',
        'duration_minutes',
        'status',
        'started_at',
        'ended_at',
        'created_at',
    )
    list_filter = ('status', 'scheduled_date', 'created_at')
    search_fields = ('meeting_code', 'title', 'project__title', 'created_by__username', 'participant__username')
    readonly_fields = ('id', 'meeting_code', 'created_at')
    ordering = ('-scheduled_date', '-scheduled_time')
