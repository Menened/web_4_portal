from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class UserProfile(models.Model):
    """Роль и настройки пользователя."""

    class Role(models.TextChoices):
        USER = "user", "Пользователь"
        MODERATOR = "moderator", "Модератор"
        ADMIN = "admin", "Администратор"

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile", verbose_name="Пользователь"
    )
    role = models.CharField("Роль", max_length=20, choices=Role.choices, default=Role.USER)
    items_per_page = models.PositiveIntegerField("Заявок на странице", default=10)
    email_notifications = models.BooleanField("E-mail уведомления", default=True)

    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

    @property
    def is_moderator(self):
        return self.role in (self.Role.MODERATOR, self.Role.ADMIN)

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN


class Service(models.Model):
    """Сервис, на который подаётся заявка."""
    name = models.CharField("Название", max_length=120, unique=True)
    description = models.TextField("Описание", blank=True)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Сервис"
        verbose_name_plural = "Сервисы"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Ticket(models.Model):
    """Заявка."""

    class Status(models.TextChoices):
        NEW = "new", "Новая"
        IN_PROGRESS = "in_progress", "В работе"
        ON_HOLD = "on_hold", "Приостановлена"
        RESOLVED = "resolved", "Решена"
        CLOSED = "closed", "Закрыта"
        REJECTED = "rejected", "Отклонена"

    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"
        CRITICAL = "critical", "Критический"

    title = models.CharField("Тема", max_length=200)
    description = models.TextField("Описание")
    service = models.ForeignKey(
        Service, on_delete=models.PROTECT, related_name="tickets", verbose_name="Сервис"
    )
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="tickets", verbose_name="Владелец"
    )
    status = models.CharField("Статус", max_length=20, choices=Status.choices, default=Status.NEW)
    priority = models.CharField(
        "Приоритет", max_length=20, choices=Priority.choices, default=Priority.MEDIUM
    )
    assignee = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_tickets", verbose_name="Исполнитель",
    )
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    updated_at = models.DateTimeField("Изменена", auto_now=True)

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"
        ordering = ["-created_at"]

    def __str__(self):
        return f"#{self.pk} {self.title}"

    @property
    def is_open(self):
        return self.status not in (self.Status.CLOSED, self.Status.REJECTED)

    @property
    def minutes_since_update(self):
        delta = timezone.now() - self.updated_at
        return delta.total_seconds() / 60


class Attachment(models.Model):
    """Вложение к заявке."""
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="attachments", verbose_name="Заявка"
    )
    file = models.FileField("Файл", upload_to="attachments/%Y/%m/")
    uploaded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, verbose_name="Загрузил"
    )
    uploaded_at = models.DateTimeField("Загружен", auto_now_add=True)

    class Meta:
        verbose_name = "Вложение"
        verbose_name_plural = "Вложения"

    def __str__(self):
        return self.file.name


class Comment(models.Model):
    """Комментарий к заявке."""
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="comments", verbose_name="Заявка"
    )
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Автор")
    text = models.TextField("Текст")
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ["created_at"]

    def __str__(self):
        return f"Комментарий от {self.author} к {self.ticket}"


class TicketHistory(models.Model):
    """История изменений заявки."""
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="history", verbose_name="Заявка"
    )
    changed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, verbose_name="Кто изменил"
    )
    field = models.CharField("Поле", max_length=50)
    old_value = models.CharField("Старое значение", max_length=200, blank=True)
    new_value = models.CharField("Новое значение", max_length=200, blank=True)
    changed_at = models.DateTimeField("Когда", auto_now_add=True)

    class Meta:
        verbose_name = "Запись истории"
        verbose_name_plural = "История изменений"
        ordering = ["-changed_at"]

    def __str__(self):
        return f"{self.ticket}: {self.field} {self.old_value}→{self.new_value}"


class AuditLog(models.Model):
    """Журнал аудита (заполняется middleware)."""
    request_id = models.CharField("Request ID", max_length=36, blank=True)
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Пользователь"
    )
    method = models.CharField("HTTP-метод", max_length=10)
    path = models.CharField("Путь", max_length=255)
    ip_address = models.GenericIPAddressField("IP-адрес", null=True, blank=True)
    user_agent = models.CharField("User-Agent", max_length=255, blank=True)
    status_code = models.PositiveIntegerField("Код ответа", default=0)
    created_at = models.DateTimeField("Время", auto_now_add=True)

    class Meta:
        verbose_name = "Запись аудита"
        verbose_name_plural = "Журнал аудита"
        ordering = ["-created_at"]

    def __str__(self):
        who = self.user.username if self.user else "аноним"
        return f"{who} {self.method} {self.path} → {self.status_code}"
