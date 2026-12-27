# test_tenant_context.py - Verifies parameterized transaction-local PostgreSQL tenant context guard.
from typing import Self
from uuid import UUID

import pytest

from common.db.tenant_context import MissingTransactionError, set_tenant_context


class _FakeCursor:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[object, ...]]] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def execute(self, sql: str, params: tuple[object, ...]) -> None:
        self.calls.append((sql, params))


class _FakeConnection:
    def __init__(self, in_atomic_block: bool) -> None:
        self.in_atomic_block = in_atomic_block
        self.fake_cursor = _FakeCursor()

    def cursor(self) -> _FakeCursor:
        return self.fake_cursor


def test_set_tenant_context_requires_uuid_and_atomic_block() -> None:
    org_id = UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
    with pytest.raises(TypeError):
        set_tenant_context(_FakeConnection(True), str(org_id))  # type: ignore[arg-type]
    with pytest.raises(MissingTransactionError):
        set_tenant_context(_FakeConnection(False), org_id)


def test_set_tenant_context_executes_parameterized_local_set_config() -> None:
    org_id = UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
    conn = _FakeConnection(True)
    set_tenant_context(conn, org_id)
    assert conn.fake_cursor.calls == [
        ("SELECT set_config('app.organization_id', %s, true)", (str(org_id),))
    ]
