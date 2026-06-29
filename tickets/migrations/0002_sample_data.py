from django.db import migrations


def add_data(apps, schema_editor):
    User = apps.get_model("auth", "User")
    UserProfile = apps.get_model("tickets", "UserProfile")
    Service = apps.get_model("tickets", "Service")
    Ticket = apps.get_model("tickets", "Ticket")
    Comment = apps.get_model("tickets", "Comment")
    History = apps.get_model("tickets", "TicketHistory")

    # пароль для всех демо-пользователей: portal123 (хранится хэшем)
    from django.contrib.auth.hashers import make_password
    pwd = make_password("portal123")

    def mkuser(username, role, staff=False, superuser=False):
        u = User.objects.create(
            username=username, password=pwd, is_staff=staff, is_superuser=superuser,
            first_name=username.capitalize(), email=f"{username}@portal.local",
        )
        UserProfile.objects.create(user=u, role=role)
        return u

    admin = mkuser("admin", "admin", staff=True, superuser=True)
    moder = mkuser("moder", "moderator", staff=True)
    ivan = mkuser("ivan", "user")
    olga = mkuser("olga", "user")

    services = {
        "vpn": Service.objects.create(name="Доступ к VPN", description="Заявки на удалённый доступ."),
        "1c": Service.objects.create(name="1С: Бухгалтерия", description="Доступы и ошибки в 1С."),
        "hw": Service.objects.create(name="Оборудование", description="Закупка и ремонт техники."),
        "mail": Service.objects.create(name="Корпоративная почта", description="Почтовые ящики и рассылки."),
    }

    def mkticket(owner, service, title, desc, status, priority, assignee=None):
        return Ticket.objects.create(
            owner=owner, service=service, title=title, description=desc,
            status=status, priority=priority, assignee=assignee,
        )

    t1 = mkticket(ivan, services["vpn"], "Не подключается VPN из дома",
                  "При подключении выдаёт ошибку 809. Нужен доступ для удалённой работы.",
                  "in_progress", "high", assignee=moder)
    t2 = mkticket(ivan, services["hw"], "Замена клавиатуры",
                  "Залип пробел на рабочей клавиатуре, прошу заменить.", "new", "low")
    t3 = mkticket(olga, services["1c"], "Ошибка при формировании отчёта",
                  "При выгрузке квартального отчёта 1С выдаёт исключение.", "new", "critical")
    t4 = mkticket(olga, services["mail"], "Создать общий ящик отдела",
                  "Нужен общий ящик sales@company для отдела продаж.", "on_hold", "medium", assignee=moder)
    t5 = mkticket(ivan, services["vpn"], "Продлить доступ к VPN",
                  "Срок действия доступа истекает, прошу продлить на год.", "resolved", "medium", assignee=moder)
    t6 = mkticket(olga, services["hw"], "Не работает монитор",
                  "Второй монитор не включается после перезагрузки.", "closed", "high", assignee=moder)

    Comment.objects.create(ticket=t1, author=moder, text="Принял в работу, проверяю настройки шлюза.")
    Comment.objects.create(ticket=t1, author=ivan, text="Спасибо! Жду.")
    Comment.objects.create(ticket=t3, author=olga, text="Прикладываю текст ошибки в описании.")

    History.objects.create(ticket=t1, changed_by=moder, field="status", old_value="Новая", new_value="В работе")
    History.objects.create(ticket=t5, changed_by=moder, field="status", old_value="В работе", new_value="Решена")
    History.objects.create(ticket=t6, changed_by=moder, field="status", old_value="Решена", new_value="Закрыта")


def remove_data(apps, schema_editor):
    apps.get_model("auth", "User").objects.all().delete()
    apps.get_model("tickets", "Service").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("tickets", "0001_initial")]
    operations = [migrations.RunPython(add_data, remove_data)]
