from rest_framework import serializers

from .models import Comment, Service, Ticket


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["id", "name", "description", "is_active"]


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.ReadOnlyField(source="author.username")

    class Meta:
        model = Comment
        fields = ["id", "ticket", "author", "text", "created_at"]
        read_only_fields = ["created_at"]


class TicketSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id", "title", "description", "service", "owner",
            "status", "status_display", "priority", "assignee",
            "created_at", "updated_at",
        ]
        read_only_fields = ["owner", "created_at", "updated_at"]
