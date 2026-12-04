from django.db import models
from django.conf import settings
from properties.models import PGProperty


class PropertyMembership(models.Model):

    class Role(models.TextChoices):
        MANAGER = "MANAGER", "Manager"
        ACCOUNTANT = "ACCOUNTANT", "Accountant"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="property_memberships"
    )

    property = models.ForeignKey(
        PGProperty,
        on_delete=models.CASCADE,
        related_name="memberships"
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices
    )

    is_active = models.BooleanField(default=True)

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "property"],
                name="unique_user_property_membership"
            )
        ]

    def __str__(self):
        return f"{self.user.full_name} - {self.property.name} ({self.role})"