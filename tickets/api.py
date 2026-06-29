"""REST API на Django REST Framework."""
from rest_framework import permissions, viewsets

from . import permissions_logic as pl
from .models import Comment, Service, Ticket
from .serializers import CommentSerializer, ServiceSerializer, TicketSerializer


class TicketAccessPermission(permissions.BasePermission):
    """Объектный доступ по роли/владельцу/статусу."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return pl.can_view_ticket(request.user, obj)
        if request.method == "DELETE":
            return pl.can_delete_ticket(request.user, obj)
        return pl.can_edit_ticket(request.user, obj)


class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [permissions.IsAuthenticated, TicketAccessPermission]

    def get_queryset(self):
        user = self.request.user
        qs = Ticket.objects.select_related("service", "owner", "assignee")
        if pl.is_moderator(user):
            return qs
        return qs.filter(owner=user)   # обычный пользователь видит только свои

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)   # владелец = текущий пользователь, из запроса не берём


class ServiceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticated]


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Comment.objects.select_related("author", "ticket")
        if pl.is_moderator(user):
            return qs
        return qs.filter(ticket__owner=user)

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)
