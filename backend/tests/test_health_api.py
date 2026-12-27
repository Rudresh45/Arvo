# test_health_api.py - Tests health, readiness, and request ID middleware responses.
from unittest.mock import MagicMock, patch
from uuid import UUID

from django.db import DatabaseError
from rest_framework.test import APIClient


def test_health_returns_ok_and_request_id() -> None:
    client = APIClient()
    response = client.get("/api/v1/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    UUID(response["X-Request-ID"])


def test_invalid_inbound_request_id_is_replaced() -> None:
    client = APIClient()
    response = client.get("/api/v1/health/", HTTP_X_REQUEST_ID="not-a-uuid")
    assert response.status_code == 200
    assert response["X-Request-ID"] != "not-a-uuid"
    UUID(response["X-Request-ID"])


def test_valid_inbound_request_id_is_echoed() -> None:
    inbound = "11111111-2222-3333-4444-555555555555"
    client = APIClient()
    response = client.get("/api/v1/health/", HTTP_X_REQUEST_ID=inbound)
    assert response.status_code == 200
    assert response["X-Request-ID"] == inbound


def test_unknown_route_returns_json_404_envelope() -> None:
    response = APIClient().get("/api/v1/missing/")
    assert response.status_code == 404
    body = response.json()
    assert body["error_code"] == "not_found"
    assert body["field_errors"] == {}
    assert body["request_id"] == response["X-Request-ID"]


def test_readiness_returns_ready_when_db_responds() -> None:
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = (1,)
    mock_cm = MagicMock()
    mock_cm.__enter__.return_value = mock_cursor
    with patch("common.api.health.connection.cursor", return_value=mock_cm):
        response = APIClient().get("/api/v1/ready/")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readiness_returns_safe_503_envelope_when_db_fails_or_returns_unexpected() -> None:
    with patch("common.api.health.connection.cursor", side_effect=DatabaseError("secret host details")):
        response = APIClient().get("/api/v1/ready/")
    assert response.status_code == 503
    body = response.json()
    assert set(body.keys()) == {"error_code", "message", "field_errors", "request_id"}
    assert body["error_code"] == "service_unavailable"
    assert "secret host details" not in body["message"]
    assert body["request_id"] == response["X-Request-ID"]

    for unexpected in (None, (0,)):
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = unexpected
        mock_cm = MagicMock()
        mock_cm.__enter__.return_value = mock_cursor
        with patch("common.api.health.connection.cursor", return_value=mock_cm):
            resp = APIClient().get("/api/v1/ready/")
        assert resp.status_code == 503
        resp_body = resp.json()
        assert set(resp_body.keys()) == {"error_code", "message", "field_errors", "request_id"}
        assert resp_body["error_code"] == "service_unavailable"
        assert resp_body["field_errors"] == {}
        assert resp_body["request_id"] == resp["X-Request-ID"]
