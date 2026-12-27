# test_m0_008_validators.py - Validates V1 schema phase ordering, state transitions, and error catalogue.
import ast
from pathlib import Path

import pytest

from m0_008_validators import (
    DEFERRED_TABLES,
    ERROR_CATALOGUE,
    STATE_TRANSITIONS,
    V1_PHASE_ORDER,
    assert_transition_allowed,
    validate_phase_order,
)


def test_v1_phase_order_has_zero_forward_fks_and_zero_deferred_tables() -> None:
    issues = validate_phase_order(V1_PHASE_ORDER, DEFERRED_TABLES)
    assert issues == []


def test_validate_phase_order_catches_forward_fk_and_deferred_leak() -> None:
    broken = {
        "m1_identity": {"users": (), "user_roles": ("warehouses",)},
        "m1_masters": {"warehouses": ("users",)},
    }
    issues = validate_phase_order(broken, {"stock_batches"})
    assert any("forward FK" in msg and "user_roles -> warehouses" in msg for msg in issues)

    leaked = {
        "m2_inventory": {"stock_batches": ()},
    }
    leak_issues = validate_phase_order(leaked, {"stock_batches"})
    assert any("deferred table" in msg and "stock_batches" in msg for msg in leak_issues)


def test_state_transition_machine_allows_valid_and_rejects_illegal() -> None:
    assert_transition_allowed("journal_entry", "DRAFT", "POSTED")
    assert_transition_allowed("sales_order", "CONFIRMED", "PARTIAL")
    assert_transition_allowed("fiscal_period", "OPEN", "CLOSED")
    assert_transition_allowed("membership", "INVITED", "ACTIVE")
    assert_transition_allowed("durable_job", "LEASED", "PENDING")

    with pytest.raises(ValueError, match="illegal transition"):
        assert_transition_allowed("journal_entry", "POSTED", "DRAFT")
    with pytest.raises(ValueError, match="illegal transition"):
        assert_transition_allowed("fiscal_period", "CLOSED", "OPEN")
    with pytest.raises(ValueError, match="illegal transition"):
        assert_transition_allowed("sales_order", "CANCELLED", "CONFIRMED")
    with pytest.raises(KeyError):
        assert_transition_allowed("unknown_entity", "A", "B")
    assert "configuration_version" in STATE_TRANSITIONS


def test_error_catalogue_matches_backend_status_codes() -> None:
    backend_handler = (
        Path(__file__).resolve().parents[3] / "backend" / "common" / "api" / "exception_handler.py"
    )
    tree = ast.parse(backend_handler.read_text(encoding="utf-8"))
    status_name_map = {
        "HTTP_400_BAD_REQUEST": 400,
        "HTTP_401_UNAUTHORIZED": 401,
        "HTTP_403_FORBIDDEN": 403,
        "HTTP_404_NOT_FOUND": 404,
        "HTTP_405_METHOD_NOT_ALLOWED": 405,
        "HTTP_409_CONFLICT": 409,
        "HTTP_429_TOO_MANY_REQUESTS": 429,
        "HTTP_503_SERVICE_UNAVAILABLE": 503,
    }
    found: dict[str, int] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "STATUS_ERROR_CODES" for t in node.targets
        ):
            assert isinstance(node.value, ast.Dict)
            for k, v in zip(node.value.keys, node.value.values, strict=True):
                assert isinstance(k, ast.Attribute) and isinstance(v, ast.Constant)
                found[str(v.value)] = status_name_map[k.attr]
    assert found
    for code, http_status in found.items():
        assert ERROR_CATALOGUE[code] == http_status
    assert ERROR_CATALOGUE["csrf_failed"] == 403
    assert ERROR_CATALOGUE["internal_error"] == 500
