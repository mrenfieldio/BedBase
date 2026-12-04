
from django.db import models
from django.conf import settings


class Document(models.Model):

    class DocumentType(models.TextChoices):
        ID_PROOF = "ID_PROOF", "Identity Proof"
        ADDRESS_PROOF = "ADDRESS_PROOF", "Address Proof"
        RENTAL_AGREEMENT = "RENTAL_AGREEMENT", "Rental Agreement"
        PROPERTY_DOCUMENT = "PROPERTY_DOCUMENT", "Property Document"
        PHOTO = "PHOTO", "Resident Photo"
        OTHER = "OTHER", "Other"

    property = models.ForeignKey(
        "properties.PGProperty",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="documents"
    )

    resident = models.ForeignKey(
        "residents.ResidentProfile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="documents"
    )

    stay = models.ForeignKey(
        "stays.Stay",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="documents"
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_documents"
    )

    document_type = models.CharField(
        max_length=30,
        choices=DocumentType.choices
    )

    title = models.CharField(max_length=200)

    file = models.FileField(
        upload_to="documents/%Y/%m/"
    )

    description = models.TextField(blank=True)

    expiry_date = models.DateField(
        null=True,
        blank=True
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title
