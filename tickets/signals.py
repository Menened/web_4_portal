from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import UserProfile


@receiver(post_save, sender=User)
def ensure_profile(sender, instance, created, **kwargs):
    """Создаём профиль (с ролью) при создании пользователя."""
    if created:
        role = UserProfile.Role.ADMIN if instance.is_superuser else UserProfile.Role.USER
        UserProfile.objects.create(user=instance, role=role)
