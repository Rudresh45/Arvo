# services.py - Provides minimal validated normalization and membership transition functions.
import hashlib
import secrets

from apps.tenancy.models import MembershipStatus

MEMBERSHIP_TRANSITIONS: dict[str, frozenset[str]] = {
    MembershipStatus.INVITED: frozenset({MembershipStatus.ACTIVE, MembershipStatus.REVOKED}),
    MembershipStatus.ACTIVE: frozenset({MembershipStatus.SUSPENDED, MembershipStatus.REVOKED}),
    MembershipStatus.SUSPENDED: frozenset({MembershipStatus.ACTIVE, MembershipStatus.REVOKED}),
    MembershipStatus.REVOKED: frozenset(),
}


def normalize_staff_username(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError("staff_username must be a string or None")
    cleaned = value.strip().lower()
    return cleaned or None


def generate_invitation_token() -> tuple[str, str]:
    raw_token = secrets.token_urlsafe(32)
    return raw_token, hash_invitation_token(raw_token)


def hash_invitation_token(raw_token: str) -> str:
    if not isinstance(raw_token, str) or not raw_token.strip():
        raise ValueError("invitation token must be non-empty")
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def assert_membership_transition(current: str, target: str) -> None:
    allowed = MEMBERSHIP_TRANSITIONS.get(current)
    if allowed is None:
        raise ValueError(f"unknown membership status: {current}")
    if target not in allowed:
        raise ValueError(f"illegal membership transition: {current} -> {target}")
