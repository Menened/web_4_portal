from django import template

from tickets import permissions_logic as pl

register = template.Library()


@register.filter
def is_moderator(user):
    return pl.is_moderator(user)


@register.filter
def can_edit(user, ticket):
    return pl.can_edit_ticket(user, ticket)


@register.filter
def dictkey(d, key):
    """Доступ к значению словаря по ключу в шаблоне (dict[key] в шаблоне недоступен)."""
    return d.get(key)
