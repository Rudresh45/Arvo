# api_v1.py - Registers v1 foundation health and session authentication endpoints.
from django.urls import path

from apps.access.api import (
    CsrfTokenView,
    LoginView,
    LogoutView,
    MeView,
    SwitchOrganizationView,
)
from common.api.health import HealthView, ReadinessView

urlpatterns = [
    path("health/", HealthView.as_view(), name="api-v1-health"),
    path("ready/", ReadinessView.as_view(), name="api-v1-ready"),
    path("auth/csrf/", CsrfTokenView.as_view(), name="api-v1-auth-csrf"),
    path("auth/login/", LoginView.as_view(), name="api-v1-auth-login"),
    path("auth/logout/", LogoutView.as_view(), name="api-v1-auth-logout"),
    path("auth/me/", MeView.as_view(), name="api-v1-auth-me"),
    path(
        "auth/switch-organization/",
        SwitchOrganizationView.as_view(),
        name="api-v1-auth-switch-org",
    ),
]
