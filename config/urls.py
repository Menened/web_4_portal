from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from tickets.api import CommentViewSet, ServiceViewSet, TicketViewSet

router = DefaultRouter()
router.register(r"tickets", TicketViewSet, basename="api-ticket")
router.register(r"services", ServiceViewSet, basename="api-service")
router.register(r"comments", CommentViewSet, basename="api-comment")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("tickets/", include("tickets.urls")),
    path("api/", include(router.urls)),
    path("api-auth/", include("rest_framework.urls")),
    path("", auth_views.LoginView.as_view(template_name="registration/login.html")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
