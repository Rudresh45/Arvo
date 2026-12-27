# test_identity_model.py - Verifies custom User model configuration and email normalization.
from unittest.mock import patch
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
    constraint_names = {c.name for c in User._meta.constraints}
    assert {
        "users_email_normalized_not_blank",
        "users_email_normalized_canonical",
        "users_email_not_blank_or_padded",
    }.issubset(constraint_names)


def test_normalize_identity_email_handles_blank_and_case() -> None:
    assert normalize_identity_email("  Owner@Example.COM ") == "owner@example.com"
    assert normalize_identity_email("   ") is None
    assert normalize_identity_email(None) is None
    with pytest.raises(TypeError):
        normalize_identity_email(123)  # type: ignore[arg-type]


def test_user_instance_supports_staff_without_email_and_uuid_pk() -> None:
    user = User(email=None, email_normalized=None, display_name="Staff One")
    assert isinstance(user.pk, UUID)
    user.set_unusable_password()
    assert not user.has_usable_password()


def test_create_user_accepts_canonical_and_rejects_conflict() -> None:
    with patch.object(User, "save"):
        u1 = User.objects.create_user(email_normalized="  Owner@Example.COM ", password="StrongPassword123!")
        assert u1.email == "Owner@Example.COM"
        assert u1.email_normalized == "owner@example.com"
        assert u1.check_password("StrongPassword123!")

        u2 = User.objects.create_user(email="  Staff@Example.COM ", password=None)
        assert u2.email == "Staff@Example.COM"
        assert u2.email_normalized == "staff@example.com"
        assert not u2.has_usable_password()

        u3 = User.objects.create_user(email_normalized=None, password=None, display_name="No Email")
        assert u3.email is None
        assert u3.email_normalized is None

        u4 = User.objects.create_user(email_normalized="a@example.com", email="   ", password=None)
        assert u4.email == "a@example.com"
        assert u4.email_normalized == "a@example.com"

        u5 = User.objects.create_user(
            email_normalized="owner@example.com",
            email="Owner@Example.com",
            password=None,
        )
        assert u5.email == "Owner@Example.com"
        assert u5.email_normalized == "owner@example.com"

        u6 = User.objects.create_user(email_normalized="   ", email="staff@example.com", password=None)
        assert u6.email == "staff@example.com"
        assert u6.email_normalized == "staff@example.com"

    with pytest.raises(ValueError, match="Conflicting email"):
        User.objects.create_user(email_normalized="a@example.com", email="b@example.com")


def test_get_by_natural_key_rejects_none_and_blank() -> None:
    with patch.object(User.objects, "get") as mock_get:
        for value in (None, "", "   ", "\t\n"):
            with pytest.raises(User.DoesNotExist):
                User.objects.get_by_natural_key(value)
        mock_get.assert_not_called()

    sentinel = User(email_normalized="owner@example.com")
    with patch.object(User.objects, "get", return_value=sentinel) as mock_get:
        assert User.objects.get_by_natural_key("  Owner@Example.COM ") is sentinel
        mock_get.assert_called_once_with(email_normalized="owner@example.com")


def test_superuser_happy_path_and_requires_email() -> None:
    with pytest.raises(ValueError):
        User.objects.create_superuser(email_normalized="  ", password="StrongPassword123!")

    with patch.object(User, "save"):
        admin = User.objects.create_superuser(
            email_normalized="  Admin@Example.COM ",
            password="StrongPassword123!",
        )
        assert admin.email_normalized == "admin@example.com"
        assert admin.is_staff is True
        assert admin.is_superuser is True
        assert admin.is_active is True
        assert admin.is_email_verified is True

    with pytest.raises(ValueError, match="Conflicting email"):
        User.objects.create_superuser(
            email_normalized="admin@example.com",
            email="other@example.com",
            password="StrongPassword123!",
        )

    with pytest.raises(ValueError, match="is_staff=True"):
        User.objects.create_superuser(
            email_normalized="admin@example.com",
            password="StrongPassword123!",
            is_staff=False,
        )
