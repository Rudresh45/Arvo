# test_tenancy_models.py - Verifies tenancy models, constraints, token hashing, and membership transitions.
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from apps.tenancy.models import (
    Branch,
    Invitation,
    Membership,
    MembershipStatus,
    Organization,
    Warehouse,
)
from apps.tenancy.selectors import UserMembershipSummary, active_memberships_for_user
from apps.tenancy.services import (
    assert_membership_transition,
    generate_invitation_token,
    hash_invitation_token,
    normalize_staff_username,
)


def test_tenancy_constraints_enforce_composite_org_uniqueness() -> None:
    org_constraints = {c.name for c in Organization._meta.constraints}
    assert {"organizations_v1_inr_only", "organizations_slug_canonical"}.issubset(org_constraints)
    assert {"branches_org_id_uniq", "branches_org_code_uniq"}.issubset(
        {c.name for c in Branch._meta.constraints}
    )
    assert {"warehouses_org_id_uniq", "warehouses_org_code_uniq"}.issubset(
        {c.name for c in Warehouse._meta.constraints}
    )
    assert {
        "memberships_org_id_uniq",
        "memberships_org_user_uniq",
        "memberships_org_staff_username_uniq",
        "memberships_staff_username_canonical",
    }.issubset({c.name for c in Membership._meta.constraints})
    assert {"invitations_org_id_uniq", "invitations_requires_target"}.issubset(
        {c.name for c in Invitation._meta.constraints}
    )


def test_staff_username_normalization() -> None:
    assert normalize_staff_username("  Cashier_01 ") == "cashier_01"
    assert normalize_staff_username("   ") is None
    assert normalize_staff_username(None) is None
    with pytest.raises(TypeError):
        normalize_staff_username(42)  # type: ignore[arg-type]


def test_invitation_token_hashing_never_stores_raw_token() -> None:
    raw, digest = generate_invitation_token()
    assert raw != digest
    assert len(digest) == 64
    assert hash_invitation_token(raw) == digest
    with pytest.raises(ValueError, match="non-empty"):
        hash_invitation_token("   ")


def test_membership_transition_rules() -> None:
    assert_membership_transition(MembershipStatus.INVITED, MembershipStatus.ACTIVE)
    assert_membership_transition(MembershipStatus.ACTIVE, MembershipStatus.SUSPENDED)
    assert_membership_transition(MembershipStatus.SUSPENDED, MembershipStatus.ACTIVE)
    assert_membership_transition(MembershipStatus.ACTIVE, MembershipStatus.REVOKED)
    with pytest.raises(ValueError, match="illegal membership transition"):
        assert_membership_transition(MembershipStatus.REVOKED, MembershipStatus.ACTIVE)
    with pytest.raises(ValueError, match="illegal membership transition"):
        assert_membership_transition(MembershipStatus.INVITED, MembershipStatus.SUSPENDED)


def test_active_memberships_for_user_uses_bootstrap_function() -> None:
    user_id, org_id, mem_id = uuid4(), uuid4(), uuid4()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [(org_id, "tenant-a", mem_id, "ACTIVE")]
    mock_cm = MagicMock()
    mock_cm.__enter__.return_value = mock_cursor
    with patch("apps.tenancy.selectors.connection.cursor", return_value=mock_cm):
        rows = active_memberships_for_user(user_id)
    assert rows == [
        UserMembershipSummary(
            organization_id=org_id,
            organization_slug="tenant-a",
            membership_id=mem_id,
            status="ACTIVE",
        )
    ]
    executed_sql, executed_params = mock_cursor.execute.call_args.args
    assert "resolve_user_memberships(%s)" in executed_sql
    assert executed_params == (user_id,)
    with pytest.raises(TypeError):
        active_memberships_for_user(str(user_id))  # type: ignore[arg-type]
