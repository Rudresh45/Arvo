# tenant_context.py - Sets transaction-local PostgreSQL tenant context safely inside atomic blocks.
from typing import Any
from uuid import UUID


class MissingTransactionError(RuntimeError):
    pass


def set_tenant_context(db_connection: Any, organization_id: UUID) -> None:
    if not isinstance(organization_id, UUID):
        raise TypeError("organization_id must be a UUID")
    if not getattr(db_connection, "in_atomic_block", False):
        raise MissingTransactionError("tenant context must be set inside an atomic transaction")
    with db_connection.cursor() as cur:
        cur.execute("SELECT set_config('app.organization_id', %s, true)", (str(organization_id),))
