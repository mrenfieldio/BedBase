
from datetime import date
from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from properties.models import PGProperty
from payments.models import Payment, PaymentRefund


ZERO = Decimal("0.00")


def get_monthly_collection_summary(
    *,
    owner,
    property_id=None,
    months=6,
):
    """
    Return monthly successful payment collections and
    successful refunds for the owner's properties.

    Payments are grouped by payment_date.
    Refunds are grouped by processed_at.
    """

    if months < 1 or months > 24:
        raise ValueError("Months must be between 1 and 24.")

    properties = PGProperty.objects.filter(
        owner=owner,
        is_active=True,
    )

    if property_id is not None:
        properties = properties.filter(id=property_id)

        if not properties.exists():
            from rest_framework.exceptions import NotFound
            raise NotFound("Property not found.")

    property_ids = properties.values_list("id", flat=True)

    today = timezone.localdate()

    # Include the current month and previous months.
    current_month = today.replace(day=1)

    month_starts = []

    year = current_month.year
    month = current_month.month

    for _ in range(months):
        month_starts.append(date(year, month, 1))

        month -= 1

        if month == 0:
            month = 12
            year -= 1

    month_starts.reverse()

    start_date = month_starts[0]

    # Successful payments grouped by receipt month.
    payment_rows = (
        Payment.objects.filter(
            property_id__in=property_ids,
            status=Payment.Status.SUCCESS,
            payment_date__date__gte=start_date,
            payment_date__date__lte=today,
        )
        .annotate(
            month=TruncMonth("payment_date"),
        )
        .values("month")
        .annotate(
            total=Sum("amount"),
        )
    )

    # Successful refunds grouped by processing month.
    refund_rows = (
        PaymentRefund.objects.filter(
            payment__property_id__in=property_ids,
            status=PaymentRefund.Status.SUCCESS,
            processed_at__date__gte=start_date,
            processed_at__date__lte=today,
        )
        .annotate(
            month=TruncMonth("processed_at"),
        )
        .values("month")
        .annotate(
            total=Sum("amount"),
        )
    )

    payments_by_month = {
        row["month"].date().replace(day=1): row["total"]
        for row in payment_rows
        if row["month"] is not None
    }

    refunds_by_month = {
        row["month"].date().replace(day=1): row["total"]
        for row in refund_rows
        if row["month"] is not None
    }

    results = []

    for month_start in month_starts:
        collection = payments_by_month.get(
            month_start,
            ZERO,
        )

        refunds = refunds_by_month.get(
            month_start,
            ZERO,
        )

        results.append({
            "month": month_start.strftime("%Y-%m"),
            "collection": collection,
            "refunds": refunds,
            "net_collection": collection - refunds,
        })

    return results
