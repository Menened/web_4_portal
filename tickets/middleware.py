"""
Кастомные middleware (основная часть ЛР4). Порядок важен — соответствует MIDDLEWARE в settings.py.

1. RequestIDMiddleware    — request id в логах и ответах.
2. CurrentUserMiddleware  — текущий пользователь в контексте запроса.
3. AuditMiddleware        — аудит: IP, user agent, метод, путь, результат.
4. RateLimitMiddleware    — ограничение частоты запросов.
5. WorkingHoursMiddleware — запрет опасных операций вне рабочего времени для не-админов.
"""
import logging
import time
import uuid

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone

from .request_context import set_current_user, set_request_id
from .models import AuditLog

logger = logging.getLogger("tickets")

SAFE_METHODS = ("GET", "HEAD", "OPTIONS")
# опасные операции, запрещённые вне рабочего времени для не-админов
DANGEROUS_METHODS = ("DELETE",)


class RequestIDMiddleware:
    """Присваивает запросу request_id и возвращает его в заголовке ответа."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # берём id из заголовка (от прокси) или генерируем новый
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.request_id = request_id
        set_request_id(request_id)

        response = self.get_response(request)

        response["X-Request-ID"] = request_id
        return response


class CurrentUserMiddleware:
    """Кладёт текущего пользователя в контекст запроса."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        set_current_user(user if (user and user.is_authenticated) else None)
        return self.get_response(request)


class AuditMiddleware:
    """Пишет в AuditLog IP, user agent, метод, путь и код ответа по каждому запросу."""

    def __init__(self, get_response):
        self.get_response = get_response

    @staticmethod
    def _client_ip(request):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR")

    def __call__(self, request):
        response = self.get_response(request)

        # не засоряем журнал статикой
        if request.path.startswith(("/static/", "/media/", "/favicon")):
            return response

        user = getattr(request, "user", None)
        try:
            AuditLog.objects.create(
                request_id=getattr(request, "request_id", ""),
                user=user if (user and user.is_authenticated) else None,
                method=request.method,
                path=request.path[:255],
                ip_address=self._client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:255],
                status_code=response.status_code,
            )
        except Exception:  # аудит не должен ломать основной запрос
            logger.exception("Не удалось записать аудит")

        logger.info("%s %s -> %s", request.method, request.path, response.status_code)
        return response


class RateLimitMiddleware:
    """Ограничивает частоту запросов по правилам из RATE_LIMIT_RULES."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.rules = getattr(settings, "RATE_LIMIT_RULES", {})

    def __call__(self, request):
        for prefix, (limit, window) in self.rules.items():
            if request.path.startswith(prefix):
                ident = request.META.get("REMOTE_ADDR", "anon")
                key = f"rl:{prefix}:{ident}"
                count = cache.get(key, 0)
                if count >= limit:
                    logger.warning("Rate limit: %s для %s", prefix, ident)
                    return JsonResponse(
                        {"detail": "Слишком много запросов. Повторите позже."},
                        status=429,
                    )
                # первый запрос — заводим окно; дальше incr (через try, т.к. падает при отсутствии ключа)
                if count == 0:
                    cache.set(key, 1, timeout=window)
                else:
                    try:
                        cache.incr(key)
                    except ValueError:
                        cache.set(key, 1, timeout=window)
                break
        return self.get_response(request)


class WorkingHoursMiddleware:
    """Запрещает опасные операции (DELETE) вне рабочего времени для не-админов."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.start = getattr(settings, "WORKING_HOURS_START", 9)
        self.end = getattr(settings, "WORKING_HOURS_END", 18)
        self.days = getattr(settings, "WORKING_DAYS", [0, 1, 2, 3, 4])

    def _within_working_hours(self):
        now = timezone.localtime()
        return now.weekday() in self.days and self.start <= now.hour < self.end

    def __call__(self, request):
        if request.method in DANGEROUS_METHODS and not self._within_working_hours():
            user = getattr(request, "user", None)
            profile = getattr(user, "profile", None) if user and user.is_authenticated else None
            is_admin = bool(profile and profile.is_admin)
            if not is_admin:
                logger.warning("Опасная операция вне рабочего времени отклонена: %s", request.path)
                return JsonResponse(
                    {"detail": "Операция запрещена вне рабочего времени."},
                    status=403,
                )
        return self.get_response(request)
