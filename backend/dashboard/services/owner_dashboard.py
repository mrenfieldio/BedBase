
import calendar
from datetime import date

from django.db.models import Count, Q, Sum
from django.utils import timezone

from properties.models import PGProperty
from pg_rooms.models import Bed
from payments.models import Payment, RentInvoice


def get_month_range(month):
    """
    Return the first and last date of a given month.
    """
    last_day = calendar.monthrange(month.year, month.month)[1]

    return (
        date(month.year, month.month, 1),
        date(month.year, month.month, last_day),
    )


def get_owner_properties(owner, property_id=None):
    """
    Return only properties belonging to the authenticated owner.

    If property_id is provided, validate that the property
    belongs to this owner.
    """
    properties = PGProperty.objects.filter(
        owner=owner,
        is_active=True,
    )

    if property_id is not None:
        properties = properties.filter(id=property_id)

        if not properties.exists():
            from rest_framework.exceptions import NotFound

            raise NotFound("Property not found.")

    return properties


def get_owner_dashboard_summary(owner, month=None, property_id=None):
    """
    Calculate the main KPI statistics for the owner dashboard.
    """

    if month is None:
        month = timezone.localdate().replace(day=1)

    properties = get_owner_properties(
        owner=owner,
        property_id=property_id,
    )

    property_ids = properties.values_list("id", flat=True)

    # Total properties
    total_properties = properties.count()

    # Bed occupancy
    bed_queryset = Bed.objects.filter(
        room__property_id__in=property_ids,
    ).exclude(
        status=Bed.Status.INACTIVE,
    )

    bed_stats = bed_queryset.aggregate(
        total_beds=Count("id"),
        occupied_beds=Count(
            "id",
            filter=Q(status=Bed.Status.OCCUPIED),
        ),
    )

    total_beds = bed_stats["total_beds"] or 0
    occupied_beds = bed_stats["occupied_beds"] or 0

    occupancy_percentage = (
        round((occupied_beds / total_beds) * 100, 2)
        if total_beds
        else 0
    )

    # Monthly successful payment collection
    month_start, month_end = get_month_range(month)

    monthly_collection = Payment.objects.filter(
        property_id__in=property_ids,
        status=Payment.Status.SUCCESS,
        payment_date__date__gte=month_start,
        payment_date__date__lte=month_end,
    ).aggregate(
        total=Sum("amount"),
    )["total"] or 0

    # Pending rent from outstanding invoices
    pending_invoices = RentInvoice.objects.filter(
        stay__property_id__in=property_ids,
        status__in=[
            RentInvoice.Status.UNPAID,
            RentInvoice.Status.PARTIALLY_PAID,
            RentInvoice.Status.OVERDUE,
        ],
    ).select_related(
        "stay",
        "stay__property",
    )

    pending_rent = sum(
        (invoice.outstanding_amount for invoice in pending_invoices),
        start=0,
    )

    return {
        "total_properties": total_properties,
        "occupied_beds": occupied_beds,
        "total_beds": total_beds,
        "occupancy_percentage": occupancy_percentage,
        "monthly_collection": monthly_collection,
        "pending_rent": pending_rent,
    }
