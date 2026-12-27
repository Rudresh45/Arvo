# test_posting_and_ops.py - Verifies payload hashing, idempotency conflict checks, and posting/ops constraints.
from decimal import Decimal
from uuid import uuid4

import pytest

from apps.operations.models import NotificationPreference, SecurityEvent
from apps.posting.models import DurableJob, IdempotencyKey, InboxEvent, OutboxEvent, PostingRecord
from apps.posting.services import hash_command_payload, verify_idempotency_hash
from common.api.errors import ConflictError


def test_hash_command_payload_and_idempotency_check() -> None:
    uid = uuid4()
    h1 = hash_command_payload({"b": Decimal("10.00"), "a": uid})
    h2 = hash_command_payload({"a": uid, "b": Decimal("10.0")})
    h3 = hash_command_payload({"a": uid, "b": Decimal("10.000001")})
    assert h1 == h2
    assert h1 != h3
    assert hash_command_payload({"z": Decimal("-0.00")}) == hash_command_payload({"z": Decimal(0)})
    verify_idempotency_hash(h1, h2)
    with pytest.raises(ConflictError):
        verify_idempotency_hash(h1, h3)
    with pytest.raises(TypeError):
        hash_command_payload({"bad": 1.5})
    with pytest.raises(ValueError, match="exponent"):
        hash_command_payload({"bad": Decimal("1E+10000000")})
    with pytest.raises(TypeError, match="strings"):
        hash_command_payload({1: "a", "1": "b"})  # type: ignore[dict-item]


def test_posting_and_operations_constraints() -> None:
    assert "idem_org_op_actor_key_uniq" in {c.name for c in IdempotencyKey._meta.constraints}
    assert {"post_rec_org_idem_uniq", "post_rec_one_reversal_uniq"}.issubset(
        {c.name for c in PostingRecord._meta.constraints}
    )
    assert "outbox_org_id_uniq" in {c.name for c in OutboxEvent._meta.constraints}
    assert "inbox_org_consumer_event_uniq" in {c.name for c in InboxEvent._meta.constraints}
    assert {"djob_org_type_dedupe_uniq", "djob_leased_has_until"}.issubset(
        {c.name for c in DurableJob._meta.constraints}
    )
    assert "notif_pref_uniq" in {c.name for c in NotificationPreference._meta.constraints}
    assert SecurityEvent._meta.db_table == "security_events"
