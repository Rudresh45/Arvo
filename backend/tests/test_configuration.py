# test_configuration.py - Verifies configuration constraints, checksums, custom field allowlists, and transitions.
import pytest

from apps.configuration.models import (
    BusinessTemplate,
    ConfigurationVersion,
    ConfigVersionStatus,
    CustomFieldDefinition,
    CustomFieldType,
    OrganizationModule,
    OrganizationSettings,
)
from apps.configuration.services import (
    assert_config_transition,
    compute_config_checksum,
    validate_custom_field_definition,
)


def test_configuration_constraints_enforce_org_isolation_and_single_active() -> None:
    assert "business_templates_code_ver_uniq" in {
        c.name for c in BusinessTemplate._meta.constraints
    }
    assert {
        "config_versions_org_id_uniq",
        "config_versions_org_num_uniq",
        "config_versions_one_active_per_org",
    }.issubset({c.name for c in ConfigurationVersion._meta.constraints})
    assert "org_modules_org_cfg_mod_uniq" in {
        c.name for c in OrganizationModule._meta.constraints
    }
    assert "custom_fields_org_cfg_entity_key_uniq" in {
        c.name for c in CustomFieldDefinition._meta.constraints
    }
    assert {
        "org_settings_one_per_org",
        "org_settings_valid_fy_month",
        "org_settings_v1_inr_only",
    }.issubset({c.name for c in OrganizationSettings._meta.constraints})


def test_config_checksum_is_deterministic_and_rejects_nan() -> None:
    c1 = compute_config_checksum({"b": 1, "a": {"y": True, "x": "ok"}})
    c2 = compute_config_checksum({"a": {"x": "ok", "y": True}, "b": 1})
    assert c1 == c2
    assert len(c1) == 64
    with pytest.raises(ValueError):
        compute_config_checksum({"bad": float("nan")})


def test_custom_field_allowlist_and_reserved_core_guards() -> None:
    validate_custom_field_definition("customer", "site_contact_name", CustomFieldType.TEXT)
    with pytest.raises(ValueError, match="unsupported custom field entity"):
        validate_custom_field_definition("journal_entry", "note_extra", CustomFieldType.TEXT)
    with pytest.raises(ValueError, match="invalid custom field key"):
        validate_custom_field_definition("customer", "Bad-Key!", CustomFieldType.TEXT)
    with pytest.raises(ValueError, match="cannot override core field"):
        validate_custom_field_definition("sales_order", "grand_total", CustomFieldType.DECIMAL)
    with pytest.raises(ValueError, match="unsupported custom field type"):
        validate_custom_field_definition("product", "extra_attr", "PYTHON_EXPR")


def test_configuration_version_transitions() -> None:
    assert_config_transition(ConfigVersionStatus.DRAFT, ConfigVersionStatus.VALIDATED)
    assert_config_transition(ConfigVersionStatus.VALIDATED, ConfigVersionStatus.ACTIVE)
    assert_config_transition(ConfigVersionStatus.ACTIVE, ConfigVersionStatus.RETIRED)
    with pytest.raises(ValueError, match="illegal configuration transition"):
        assert_config_transition(ConfigVersionStatus.DRAFT, ConfigVersionStatus.ACTIVE)
    with pytest.raises(ValueError, match="illegal configuration transition"):
        assert_config_transition(ConfigVersionStatus.RETIRED, ConfigVersionStatus.ACTIVE)
