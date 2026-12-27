# services.py - Validates allowlisted configuration versions, checksums, and custom field definitions.
import hashlib
import json
import re
from typing import Any

from apps.configuration.models import ConfigVersionStatus, CustomFieldType

FIELD_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{1,79}$")
ALLOWLISTED_CUSTOM_FIELD_ENTITIES = frozenset(
    {"customer", "supplier", "product", "sales_order", "purchase_order"}
)
RESERVED_CORE_FIELDS = frozenset(
    {
        "id",
        "organization",
        "organization_id",
        "status",
        "version",
        "subtotal",
        "discount_total",
        "taxable_total",
        "tax_total",
        "tax_amount",
        "grand_total",
        "gstin",
        "created_at",
        "updated_at",
    }
)
CONFIG_TRANSITIONS: dict[str, frozenset[str]] = {
    ConfigVersionStatus.DRAFT: frozenset({ConfigVersionStatus.VALIDATED, ConfigVersionStatus.RETIRED}),
    ConfigVersionStatus.VALIDATED: frozenset({ConfigVersionStatus.ACTIVE, ConfigVersionStatus.RETIRED}),
    ConfigVersionStatus.ACTIVE: frozenset({ConfigVersionStatus.RETIRED}),
    ConfigVersionStatus.RETIRED: frozenset(),
}


def compute_config_checksum(config: dict[str, Any]) -> str:
    canonical = json.dumps(config, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_custom_field_definition(entity_code: str, field_key: str, field_type: str) -> None:
    if entity_code not in ALLOWLISTED_CUSTOM_FIELD_ENTITIES:
        raise ValueError(f"unsupported custom field entity: {entity_code}")
    if not FIELD_KEY_RE.match(field_key):
        raise ValueError(f"invalid custom field key: {field_key}")
    if field_key in RESERVED_CORE_FIELDS:
        raise ValueError(f"custom field cannot override core field: {field_key}")
    if field_type not in CustomFieldType.values:
        raise ValueError(f"unsupported custom field type: {field_type}")


def assert_config_transition(current: str, target: str) -> None:
    allowed = CONFIG_TRANSITIONS.get(current)
    if allowed is None:
        raise ValueError(f"unknown configuration status: {current}")
    if target not in allowed:
        raise ValueError(f"illegal configuration transition: {current} -> {target}")
