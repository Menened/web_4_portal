from django.contrib import admin

from .models import (AuditLog, Attachment, Comment, Service, Ticket,
                     TicketHistory, UserProfile)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "items_per_page", "email_notifications")
    list_filter = ("role",)
    search_fields = ("user__username",)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0


class TicketHistoryInline(admin.TabularInline):
    model = TicketHistory
    extra = 0
    readonly_fields = ("changed_by", "field", "old_value", "new_value", "changed_at")
    can_delete = False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "service", "owner", "status", "priority", "updated_at")
    list_filter = ("status", "priority", "service")
    search_fields = ("title", "owner__username")
    date_hierarchy = "created_at"
    inlines = [CommentInline, AttachmentInline, TicketHistoryInline]


@admin.register(TicketHistory)
class TicketHistoryAdmin(admin.ModelAdmin):
    list_display = ("ticket", "field", "old_value", "new_value", "changed_by", "changed_at")
    list_filter = ("field",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "method", "path", "status_code", "ip_address", "request_id")
    list_filter = ("method", "status_code")
    search_fields = ("path", "user__username", "request_id")
    date_hierarchy = "created_at"
    readonly_fields = [f.name for f in AuditLog._meta.fields]


admin.site.register(Comment)
admin.site.register(Attachment)
admin.site.site_header = "Корпоративный портал заявок — администрирование"
admin.site.site_title = "Портал заявок"
