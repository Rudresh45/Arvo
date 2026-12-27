# urls.py - Mounts versioned API routes and JSON error handlers for backend.
from django.urls import include, path

handler400 = "common.api.errors.bad_request_view"
handler403 = "common.api.errors.permission_denied_view"
handler404 = "common.api.errors.not_found_view"
handler500 = "common.api.errors.server_error_view"

urlpatterns = [
    path("api/v1/", include("config.api_v1")),
]
