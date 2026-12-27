# api_v1.py - Registers verified v1 foundation endpoints only.
from django.urls import path

from common.api.health import HealthView, ReadinessView

urlpatterns = [
    path("health/", HealthView.as_view(), name="api-v1-health"),
    path("ready/", ReadinessView.as_view(), name="api-v1-ready"),
]
