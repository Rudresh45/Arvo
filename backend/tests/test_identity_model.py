# test_identity_model.py - Verifies custom User model configuration and email normalization.
from uuid import UUID

import pytest
from django.apps import apps
from django.conf import settings

from apps.identity.models import User, normalize_identity_email


def test_custom_user_model_is_active_auth_model() -> None:
    assert settings.AUTH_USER_MODEL == "identity.User"
    assert apps.get_model(settings.AUTH_USER_MODEL) is User
    assert User._meta.db_table == "users"
    assert User.USERNAME_FIELD == "email_normalized"


def test_normalize_identity_email_handles_blank_and_case() -> None:
    assert normalize_identity_email("  Owner@Example.COM ") == "owner@example.com"
    assert normalize_identity_email("   ") is None
    assert normalize_identity_email(None) is None


def test_user_instance_supports_staff_without_email_and_uuid_pk() -> None:
    user = User(email=None, email_normalized=None, display_name="Staff One")
    assert isinstance(user.pk, UUID)
    user.set_unusable_password()
    assert not user.has_usable_password()


def test_superuser_requires_email() -> None:
    with pytest.raises(ValueError):
        User.objects.create_superuser(email_normalized="  ", password="StrongPassword123!")
