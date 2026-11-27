from rest_framework import serializers
from ai.models import AIConversation, AIMessage, AIUsageLog, AIProjectAnalysis, AIProposalGeneration


class AIMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIMessage
        fields = ['id', 'role', 'content', 'created_at']


class AIConversationSerializer(serializers.ModelSerializer):
    messages = AIMessageSerializer(many=True, read_only=True)

    class Meta:
        model = AIConversation
        fields = ['id', 'title', 'created_at', 'updated_at', 'messages']


class AIUsageLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIUsageLog
        fields = ['id', 'feature', 'tokens_used', 'metadata', 'created_at']


class AIProjectAnalysisSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source='project.title', read_only=True)

    class Meta:
        model = AIProjectAnalysis
        fields = ['id', 'project', 'project_title', 'analysis_data', 'created_at', 'updated_at']
