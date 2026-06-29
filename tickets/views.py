import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from . import permissions_logic as pl
from .forms import CommentForm, TicketForm, TicketModerationForm
from .models import Service, Ticket, TicketHistory

logger = logging.getLogger("tickets")


@login_required
def ticket_list(request):
    """Список заявок с фильтрами по статусу, сервису и приоритету."""
    qs = Ticket.objects.select_related("service", "owner", "assignee")
    if not pl.is_moderator(request.user):
        qs = qs.filter(owner=request.user)   # обычный пользователь видит только свои

    status = request.GET.get("status")
    service = request.GET.get("service")
    priority = request.GET.get("priority")
    if status:
        qs = qs.filter(status=status)
    if service:
        qs = qs.filter(service_id=service)
    if priority:
        qs = qs.filter(priority=priority)

    context = {
        "tickets": qs,
        "services": Service.objects.all(),
        "statuses": Ticket.Status.choices,
        "priorities": Ticket.Priority.choices,
        "f": {"status": status, "service": service, "priority": priority},
        "is_moderator": pl.is_moderator(request.user),
    }
    return render(request, "tickets/ticket_list.html", context)


@login_required
def ticket_detail(request, pk):
    """Карточка заявки: описание, вложения, история и комментарии."""
    ticket = get_object_or_404(
        Ticket.objects.select_related("service", "owner", "assignee"), pk=pk
    )
    if not pl.can_view_ticket(request.user, ticket):
        raise PermissionDenied("Нет доступа к этой заявке.")

    if request.method == "POST" and "add_comment" in request.POST:
        if not pl.can_comment(request.user, ticket):
            raise PermissionDenied
        form = CommentForm(request.POST)
        if form.is_valid():
            c = form.save(commit=False)
            c.ticket = ticket
            c.author = request.user
            c.save()
            messages.success(request, "Комментарий добавлен.")
            return redirect("tickets:detail", pk=pk)
    else:
        form = CommentForm()

    context = {
        "ticket": ticket,
        "comment_form": form,
        "can_edit": pl.can_edit_ticket(request.user, ticket),
        "can_change_status": pl.can_change_status(request.user, ticket),
        "can_delete": pl.can_delete_ticket(request.user, ticket),
    }
    return render(request, "tickets/ticket_detail.html", context)


@login_required
def ticket_create(request):
    """Создание заявки. Владелец — текущий пользователь."""
    if request.method == "POST":
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.owner = request.user
            ticket.save()
            TicketHistory.objects.create(
                ticket=ticket, changed_by=request.user,
                field="status", old_value="", new_value="Новая",
            )
            logger.info("Создана заявка #%s пользователем %s", ticket.pk, request.user)
            messages.success(request, f"Заявка #{ticket.pk} создана.")
            return redirect("tickets:detail", pk=ticket.pk)
    else:
        form = TicketForm()
    return render(request, "tickets/ticket_form.html", {"form": form, "mode": "create"})


@login_required
def ticket_edit(request, pk):
    """Редактирование заявки с проверкой прав (роль/владелец/статус/время)."""
    ticket = get_object_or_404(Ticket, pk=pk)
    if not pl.can_edit_ticket(request.user, ticket):
        raise PermissionDenied("Редактирование недоступно для текущего статуса/роли.")
    if request.method == "POST":
        form = TicketForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            messages.success(request, "Заявка обновлена.")
            return redirect("tickets:detail", pk=pk)
    else:
        form = TicketForm(instance=ticket)
    return render(request, "tickets/ticket_form.html", {"form": form, "mode": "edit", "ticket": ticket})


@login_required
def moderator_panel(request):
    """Панель модератора: смена статуса/исполнителя с записью в историю."""
    if not pl.is_moderator(request.user):
        raise PermissionDenied("Доступно только модераторам.")

    tickets = Ticket.objects.select_related("service", "owner", "assignee").filter(
        status__in=[Ticket.Status.NEW, Ticket.Status.IN_PROGRESS, Ticket.Status.ON_HOLD]
    )

    if request.method == "POST":
        ticket = get_object_or_404(Ticket, pk=request.POST.get("ticket_id"))
        if not pl.can_change_status(request.user, ticket):
            raise PermissionDenied
        old_status = ticket.get_status_display()
        form = TicketModerationForm(request.POST, instance=ticket)
        if form.is_valid():
            updated = form.save()
            if updated.get_status_display() != old_status:
                TicketHistory.objects.create(
                    ticket=updated, changed_by=request.user, field="status",
                    old_value=old_status, new_value=updated.get_status_display(),
                )
            messages.success(request, f"Заявка #{updated.pk} обновлена.")
            return redirect("tickets:moderator")

    forms = {t.pk: TicketModerationForm(instance=t) for t in tickets}
    return render(request, "tickets/moderator_panel.html",
                  {"tickets": tickets, "forms": forms})
