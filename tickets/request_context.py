"""
Контекст текущего запроса на contextvars: request_id и текущий пользователь.

Позволяет получать их в логах, моделях и сигналах без передачи request вручную.
"""
import contextvars

_request_id = contextvars.ContextVar("request_id", default="-")
_current_user = contextvars.ContextVar("current_user", default=None)


def set_request_id(value):
    _request_id.set(value)


def get_request_id():
    return _request_id.get()


def set_current_user(user):
    _current_user.set(user)


def get_current_user():
    return _current_user.get()
