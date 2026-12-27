# models.py - Defines the global custom User model before initial authentication migrations.
from typing import Any, ClassVar

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower, Trim

from common.db.base_models import UUIDTimestampModel


def normalize_identity_email(email: str | None) -> str | None:
    if email is None:
        return None
    if not isinstance(email, str):
        raise TypeError("email must be a string or None")
    cleaned = email.strip().lower()
    return cleaned or None


class UserManager(BaseUserManager["User"]):
    def get_by_natural_key(self, username: str | None) -> "User":
        normalized = normalize_identity_email(username)
        if normalized is None:
            raise self.model.DoesNotExist("Identity lookup requires a non-blank email.")
        return self.get(**{self.model.USERNAME_FIELD: normalized})

    def create_user(
        self,
        email_normalized: str | None = None,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":
        raw_email = extra_fields.pop("email", None)
        norm_from_primary = normalize_identity_email(email_normalized)
        norm_from_email = normalize_identity_email(raw_email)
        if (
            norm_from_primary is not None
            and norm_from_email is not None
            and norm_from_primary != norm_from_email
        ):
            raise ValueError("Conflicting email and email_normalized values.")
        normalized = norm_from_primary if norm_from_primary is not None else norm_from_email
        display_source = raw_email if norm_from_email is not None else email_normalized
        display_email = (
            display_source.strip()
            if isinstance(display_source, str) and display_source.strip()
            else None
        )
        user = self.model(
            email=display_email,
            email_normalized=normalized,
            **extra_fields,
        )
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email_normalized: str | None = None,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":
        normalized = normalize_identity_email(email_normalized)
        if not normalized:
            raise ValueError("Superuser requires a non-empty email address.")
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_email_verified", True)
        if extra_fields.get("is_staff") is not True or extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_staff=True and is_superuser=True.")
        return self.create_user(email_normalized=normalized, password=password, **extra_fields)


class User(UUIDTimestampModel, AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(max_length=254, null=True, blank=True)
    email_normalized = models.EmailField(max_length=254, unique=True, null=True, blank=True)
    display_name = models.CharField(max_length=160, default="", blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email_normalized"
    REQUIRED_FIELDS: ClassVar[list[str]] = []

    class Meta:
        db_table = "users"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(email_normalized__isnull=True) | ~Q(email_normalized=""),
                name="users_email_normalized_not_blank",
            ),
            models.CheckConstraint(
                condition=Q(email_normalized__isnull=True)
                | (Q(email_normalized=Lower(Trim("email_normalized"))) & ~Q(email_normalized="")),
                name="users_email_normalized_canonical",
            ),
            models.CheckConstraint(
                condition=Q(email__isnull=True) | (Q(email=Trim("email")) & ~Q(email="")),
                name="users_email_not_blank_or_padded",
            ),
        ]

    def __str__(self) -> str:
        return self.email_normalized or str(self.pk)
