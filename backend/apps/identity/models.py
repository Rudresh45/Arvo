# models.py - Defines the global custom User model before initial authentication migrations.
from typing import Any, ClassVar

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models import Q

from common.db.base_models import UUIDTimestampModel


def normalize_identity_email(email: str | None) -> str | None:
    if email is None:
        return None
    cleaned = email.strip().lower()
    return cleaned or None


class UserManager(BaseUserManager["User"]):
    def create_user(
        self,
        email: str | None = None,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":
        normalized = normalize_identity_email(email)
        user = self.model(
            email=email.strip() if isinstance(email, str) and email.strip() else None,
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
        return self.create_user(email=normalized, password=password, **extra_fields)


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
        ]

    def __str__(self) -> str:
        return self.email_normalized or str(self.pk)
