# m0_008_validators.py - Validates V1 schema phase ordering, state transitions, and error catalogue.
from __future__ import annotations

DEFERRED_TABLES: frozenset[str] = frozenset(
    {
        "ai_action_requests",
        "ai_conversations",
        "ai_messages",
        "automation_rules",
        "automation_runs",
        "custom_entities",
        "custom_records",
        "departments",
        "document_access_grants",
        "document_chunks",
        "plans",
        "product_barcodes",
        "stock_batch_balances",
        "stock_batches",
        "subscriptions",
        "usage_records",
    }
)

V1_PHASE_ORDER: dict[str, dict[str, tuple[str, ...]]] = {
    "m1_identity_tenancy": {
        "users": (),
        "organizations": ("users",),
        "memberships": ("organizations", "users"),
        "branches": ("organizations",),
        "warehouses": ("organizations", "branches"),
        "invitations": ("organizations", "memberships"),
        "permissions": (),
        "roles": ("organizations",),
        "role_permissions": ("organizations", "roles", "permissions"),
        "user_roles": ("organizations", "memberships", "roles", "branches", "warehouses"),
        "audit_logs": ("organizations",),
    },
    "m1_configuration": {
        "module_registry": (),
        "business_templates": (),
        "configuration_versions": ("organizations", "business_templates", "memberships"),
        "organization_modules": ("organizations", "configuration_versions", "module_registry"),
        "custom_field_definitions": ("organizations", "configuration_versions"),
        "organization_settings": ("organizations", "configuration_versions", "branches"),
    },
    "m1_masters": {
        "units_of_measure": ("organizations",),
        "price_lists": ("organizations",),
        "product_categories": ("organizations",),
        "products": ("organizations", "product_categories"),
        "product_variants": ("organizations", "products", "units_of_measure"),
        "uom_conversions": ("organizations", "product_variants", "units_of_measure"),
        "price_list_items": ("organizations", "price_lists", "product_variants", "units_of_measure"),
        "customers": ("organizations", "price_lists"),
        "customer_contacts": ("organizations", "customers"),
        "customer_addresses": ("organizations", "customers"),
        "suppliers": ("organizations",),
        "supplier_contacts": ("organizations", "suppliers"),
        "supplier_addresses": ("organizations", "suppliers"),
        "supplier_products": ("organizations", "suppliers", "product_variants", "units_of_measure"),
        "import_batches": ("organizations", "memberships"),
    },
    "m2_inventory_finance": {
        "accounts": ("organizations",),
        "fiscal_years": ("organizations",),
        "fiscal_periods": ("organizations", "fiscal_years"),
        "posting_records": ("organizations", "memberships"),
        "stock_balances": ("organizations", "warehouses", "product_variants"),
        "stock_movements": ("organizations", "warehouses", "product_variants", "posting_records"),
        "journal_entries": ("organizations", "fiscal_periods", "posting_records"),
        "journal_entry_lines": ("organizations", "journal_entries", "accounts"),
        "idempotency_keys": ("organizations", "users"),
        "outbox_events": ("organizations", "posting_records"),
        "durable_jobs": ("organizations",),
    },
    "m3_distribution": {
        "quotations": ("organizations", "branches", "customers", "configuration_versions", "memberships"),
        "quotation_items": ("organizations", "quotations", "product_variants", "units_of_measure"),
        "sales_orders": ("organizations", "branches", "customers", "quotations", "configuration_versions", "memberships"),
        "sales_order_items": ("organizations", "sales_orders", "product_variants", "units_of_measure", "warehouses"),
        "stock_reservations": ("organizations", "sales_order_items", "warehouses", "product_variants"),
        "deliveries": ("organizations", "branches", "sales_orders", "warehouses", "configuration_versions", "memberships"),
        "delivery_items": ("organizations", "deliveries", "sales_order_items", "product_variants"),
        "purchase_orders": ("organizations", "branches", "suppliers", "configuration_versions", "memberships"),
        "purchase_order_items": ("organizations", "purchase_orders", "product_variants", "units_of_measure"),
        "goods_receipts": ("organizations", "branches", "purchase_orders", "warehouses", "configuration_versions", "memberships"),
        "goods_receipt_items": ("organizations", "goods_receipts", "purchase_order_items", "product_variants"),
        "invoices": ("organizations", "branches", "customers", "configuration_versions", "memberships"),
        "supplier_bills": ("organizations", "branches", "suppliers", "configuration_versions", "memberships"),
        "open_items": ("organizations",),
        "payments": ("organizations", "branches", "configuration_versions", "memberships"),
        "payment_allocations": ("organizations", "payments", "open_items"),
    },
    "m4_tax_and_documents": {
        "tax_registrations": ("organizations", "branches"),
        "tax_codes": ("organizations",),
        "document_sequences": ("organizations", "branches"),
        "documents": ("organizations", "memberships"),
        "document_versions": ("organizations", "documents", "memberships"),
    },
}

STATE_TRANSITIONS: dict[str, dict[str, frozenset[str]]] = {
    "membership": {
        "INVITED": frozenset({"ACTIVE", "REVOKED"}),
        "ACTIVE": frozenset({"SUSPENDED", "REVOKED"}),
        "SUSPENDED": frozenset({"ACTIVE", "REVOKED"}),
        "REVOKED": frozenset(),
    },
    "configuration_version": {
        "DRAFT": frozenset({"VALIDATED", "RETIRED"}),
        "VALIDATED": frozenset({"ACTIVE", "RETIRED"}),
        "ACTIVE": frozenset({"RETIRED"}),
        "RETIRED": frozenset(),
    },
    "fiscal_period": {
        "OPEN": frozenset({"CLOSED"}),
        "CLOSED": frozenset(),
    },
    "journal_entry": {
        "DRAFT": frozenset({"POSTED"}),
        "POSTED": frozenset(),
    },
    "sales_order": {
        "DRAFT": frozenset({"PENDING_APPROVAL", "CONFIRMED", "CANCELLED"}),
        "PENDING_APPROVAL": frozenset({"CONFIRMED", "CANCELLED"}),
        "CONFIRMED": frozenset({"PARTIAL", "FULFILLED", "CANCELLED"}),
        "PARTIAL": frozenset({"FULFILLED", "CANCELLED"}),
        "FULFILLED": frozenset(),
        "CANCELLED": frozenset(),
    },
    "delivery": {
        "DRAFT": frozenset({"PICKING", "CANCELLED"}),
        "PICKING": frozenset({"READY", "CANCELLED"}),
        "READY": frozenset({"DISPATCHED", "CANCELLED"}),
        "DISPATCHED": frozenset({"DELIVERED"}),
        "DELIVERED": frozenset(),
        "CANCELLED": frozenset(),
    },
    "purchase_order": {
        "DRAFT": frozenset({"PENDING_APPROVAL", "APPROVED", "CANCELLED"}),
        "PENDING_APPROVAL": frozenset({"APPROVED", "CANCELLED"}),
        "APPROVED": frozenset({"PARTIAL", "RECEIVED", "CANCELLED"}),
        "PARTIAL": frozenset({"RECEIVED", "CANCELLED"}),
        "RECEIVED": frozenset(),
        "CANCELLED": frozenset(),
    },
    "goods_receipt": {
        "DRAFT": frozenset({"POSTED", "CANCELLED"}),
        "POSTED": frozenset(),
        "CANCELLED": frozenset(),
    },
    "durable_job": {
        "PENDING": frozenset({"LEASED"}),
        "LEASED": frozenset({"DONE", "FAILED", "PENDING"}),
        "DONE": frozenset(),
        "FAILED": frozenset({"PENDING"}),
    },
}

ERROR_CATALOGUE: dict[str, int] = {
    "validation_error": 400,
    "unauthorized": 401,
    "permission_denied": 403,
    "csrf_failed": 403,
    "not_found": 404,
    "method_not_allowed": 405,
    "conflict": 409,
    "rate_limited": 429,
    "internal_error": 500,
    "service_unavailable": 503,
}


def validate_phase_order(
    phases: dict[str, dict[str, tuple[str, ...]]],
    deferred: frozenset[str] | set[str],
) -> list[str]:
    issues: list[str] = []
    seen: set[str] = set()
    for phase_name, tables in phases.items():
        current_phase_tables = set(tables.keys())
        for table_name in tables:
            if table_name in deferred:
                issues.append(f"{phase_name}: deferred table leaked into V1: {table_name}")
        available = seen | current_phase_tables
        for table_name, deps in tables.items():
            for dep in deps:
                if dep not in available:
                    issues.append(f"{phase_name}: forward FK {table_name} -> {dep}")
        seen.update(current_phase_tables)
    return issues


def assert_transition_allowed(entity: str, current: str, target: str) -> None:
    transitions = STATE_TRANSITIONS[entity]
    if current not in transitions:
        raise ValueError(f"unknown state {current} for {entity}")
    if target not in transitions[current]:
        raise ValueError(f"illegal transition {entity}: {current} -> {target}")
