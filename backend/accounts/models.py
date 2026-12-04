
from django.db import models
from django.contrib.auth.models import (AbstractUser,BaseUserManager,)
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):

        if not email:
            raise ValueError("Email address is required")

        email = self.normalize_email(email)

        user = self.model(
            email=email,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password=None, **extra_fields):

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("account_type", "PLATFORM_ADMIN")

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True")

        return self.create_user(
            email,
            password,
            **extra_fields
        )


class User(AbstractUser):

    class AccountType(models.TextChoices):
        PLATFORM_ADMIN = "PLATFORM_ADMIN", "Platform Admin"
        OWNER = "OWNER", "PG Owner"
        STAFF = "STAFF", "Staff"
        RESIDENT = "RESIDENT", "Resident"

    username = None

    email = models.EmailField(
        unique=True,
        max_length=255
    )

    full_name = models.CharField(
        max_length=150
    )

    phone = models.CharField(
        max_length=15,
        unique=True,
        null=True,
        blank=True
    )

    account_type = models.CharField(
        max_length=20,
        choices=AccountType.choices,
        default=AccountType.RESIDENT
    )

    email_verified = models.BooleanField(
        default=False
    )
    google_id = models.CharField(
    max_length=255,
    unique=True,
    null=True,
    blank=True
)

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = ["full_name", "phone"]

    objects = UserManager()

    def __str__(self):
        return f"{self.full_name} ({self.email})"
    

class EmailOTP(models.Model):

    email = models.EmailField(unique=True)

    otp_hash = models.CharField(max_length=255)

    created_at = models.DateTimeField(auto_now_add=True)

    expires_at = models.DateTimeField()

    last_sent_at = models.DateTimeField()

    attempts = models.PositiveIntegerField(default=0)

    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )

    consumed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def is_expired(self):
        return timezone.now() > self.expires_at

    def __str__(self):
        return self.email
