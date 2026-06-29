"""
Логика прав доступа к действиям над заявкой.

Зависит от роли пользователя, владельца, статуса заявки и времени
последнего изменения (updated_at).
"""
from django.conf import settings

# владелец может править свою заявку только в этих статусах
EDITABLE_STATUSES_FOR_OWNER = {"new", "in_progress", "on_hold"}
# и только в течение окна по времени после последнего изменения
OWNER_EDIT_WINDOW_MINUTES = 24 * 60  # 24 часа


def _profile(user):
    return getattr(user, "profile", None) if (user and user.is_authenticated) else None


def is_moderator(user):
    p = _profile(user)
    return bool(p and p.is_moderator)


def is_admin(user):
    p = _profile(user)
    return bool(p and p.is_admin)


def can_view_ticket(user, ticket):
    """Видеть заявку может владелец, исполнитель, модератор и админ."""
    if not user.is_authenticated:
        return False
    return (
        ticket.owner_id == user.id
        or ticket.assignee_id == user.id
        or is_moderator(user)
    )


def can_edit_ticket(user, ticket):
    """
    Редактировать заявку может:
    - админ — всегда;
    - модератор — пока заявка открыта;
    - владелец — только в разрешённых статусах и в пределах окна по времени.
    """
    if not user.is_authenticated:
        return False
    if is_admin(user):
        return True
    if is_moderator(user):
        return ticket.is_open
    if ticket.owner_id == user.id:
        return (
            ticket.status in EDITABLE_STATUSES_FOR_OWNER
            and ticket.minutes_since_update <= OWNER_EDIT_WINDOW_MINUTES
        )
    return False


def can_change_status(user, ticket):
    """Менять статус могут модераторы и админы (владелец — нет)."""
    return is_moderator(user) and (ticket.is_open or is_admin(user))


def can_delete_ticket(user, ticket):
    """Удалять заявку может только администратор."""
    return is_admin(user)


def can_comment(user, ticket):
    """Комментировать может тот, кто видит заявку."""
    return can_view_ticket(user, ticket)
