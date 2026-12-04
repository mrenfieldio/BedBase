
from django.db import transaction
from django.db.models import Q
from rest_framework.exceptions import ValidationError
from .models import Stay
from pg_rooms.models import Bed
from residents.models import ResidentProfile
from properties.models import PGProperty
from django.utils import timezone




@transaction.atomic
def allocate_bed(
    *,
    resident_id,
    property_id,
    bed_id,
    move_in_date,
    expected_move_out_date,
    monthly_rent,
    owner
):
    # Lock the property
    try:
        property_obj = PGProperty.objects.select_for_update().get(
            id=property_id,
            owner=owner,
            is_active=True
        )
    except PGProperty.DoesNotExist:
        raise ValidationError({
            "property": "Property not found or access denied."
        })

    # Lock the bed and its room
    try:
        bed = Bed.objects.select_for_update().select_related(
            "room"
        ).get(
            id=bed_id,
            room__property=property_obj
        )
    except Bed.DoesNotExist:
        raise ValidationError({
            "bed": "Bed does not exist in this property."
        })

    # Check bed status
    if bed.status != Bed.Status.AVAILABLE:
        raise ValidationError({
            "bed": "This bed is not available."
        })

    # Validate resident
    try:
        resident = ResidentProfile.objects.get(
            id=resident_id,
            user__account_type="RESIDENT",
            user__is_active=True
        )
    except ResidentProfile.DoesNotExist:
        raise ValidationError({
            "resident": "Resident account not found."
        })

    # Validate dates
    if (
        expected_move_out_date
        and expected_move_out_date < move_in_date
    ):
        raise ValidationError({
            "expected_move_out_date": "Move-out date cannot be before move-in date."
        })

    active_statuses = [
        Stay.Status.RESERVED,
        Stay.Status.ACTIVE,
        Stay.Status.NOTICE_PERIOD
    ]

    # Check for overlapping bed allocations
    bed_conflict = Stay.objects.filter(
        bed=bed,
        status__in=active_statuses
    ).filter(
        Q(expected_move_out_date__isnull=True) |
        Q(expected_move_out_date__gte=move_in_date)
    )

    if expected_move_out_date:
        bed_conflict = bed_conflict.filter(
            move_in_date__lte=expected_move_out_date
        )

    if bed_conflict.exists():
        raise ValidationError({
            "bed": "This bed already has an overlapping stay."
        })

    # Check overlapping stays for this resident
    resident_conflict = Stay.objects.filter(
        resident=resident,
        status__in=active_statuses
    ).filter(
        Q(expected_move_out_date__isnull=True) |
        Q(expected_move_out_date__gte=move_in_date)
    )

    if expected_move_out_date:
        resident_conflict = resident_conflict.filter(
            move_in_date__lte=expected_move_out_date
        )

    if resident_conflict.exists():
        raise ValidationError({
            "resident": "This resident already has an overlapping stay."
        })

    # Create reserved stay
    stay = Stay.objects.create(
        resident=resident,
        property=property_obj,
        bed=bed,
        notice_period_days=property_obj.default_notice_days,
        move_in_date=move_in_date,
        expected_move_out_date=expected_move_out_date,
        monthly_rent=monthly_rent,
        status=Stay.Status.RESERVED
    )

    return stay



@transaction.atomic
def check_in_stay(*, stay_id, owner):

    try:
        stay = Stay.objects.select_for_update().select_related(
            "property"
        ).get(
            id=stay_id,
            property__owner=owner
        )
    except Stay.DoesNotExist:
        raise ValidationError({
            "stay": "Stay not found or access denied."
        })

    if stay.status != Stay.Status.RESERVED:
        raise ValidationError({
            "status": "Only reserved stays can be checked in."
        })

    bed = Bed.objects.select_for_update().get(pk=stay.bed_id)

    if bed.status != Bed.Status.AVAILABLE:
        raise ValidationError({
            "bed": "This bed is not available for check-in."
        })

    today = timezone.localdate()

    if stay.move_in_date > today:
        raise ValidationError({
            "move_in_date": "The resident's scheduled move-in date has not arrived."
        })

    stay.status = Stay.Status.ACTIVE
    stay.save(update_fields=["status", "updated_at"])

    bed.status = Bed.Status.OCCUPIED
    bed.save(update_fields=["status", "updated_at"])

    return stay


@transaction.atomic
def check_out_stay(*, stay_id, owner, actual_move_out_date=None):

    try:
        stay = Stay.objects.select_for_update().select_related(
            "property"
        ).get(
            id=stay_id,
            property__owner=owner
        )
    except Stay.DoesNotExist:
        raise ValidationError({
            "stay": "Stay not found or access denied."
        })

    if stay.status not in [
        Stay.Status.ACTIVE,
        Stay.Status.NOTICE_PERIOD
    ]:
        raise ValidationError({
            "status": "Only active or notice-period stays can be checked out."
        })

    checkout_date = actual_move_out_date or timezone.localdate()

    if checkout_date < stay.move_in_date:
        raise ValidationError({
            "actual_move_out_date": "Checkout date cannot be before the move-in date."
        })

    bed = Bed.objects.select_for_update().get(pk=stay.bed_id)

    stay.status = Stay.Status.COMPLETED
    stay.actual_move_out_date = checkout_date
    stay.save(
        update_fields=[
            "status",
            "actual_move_out_date",
            "updated_at"
        ]
    )

    # Preserve maintenance and inactive bed statuses.
    # Also avoid releasing a bed if another active stay exists.
    other_active_stay = Stay.objects.filter(
        bed=bed,
        status__in=[
            Stay.Status.ACTIVE,
            Stay.Status.NOTICE_PERIOD
        ]
    ).exclude(pk=stay.pk).exists()

    if not other_active_stay:
        if bed.status == Bed.Status.OCCUPIED:
            bed.status = Bed.Status.AVAILABLE
            bed.save(update_fields=["status", "updated_at"])

    return stay


@transaction.atomic
def put_stay_on_notice(
    *,
    stay_id,
    owner,
    expected_move_out_date
):

    try:
        stay = Stay.objects.select_for_update().get(
            id=stay_id,
            property__owner=owner
        )
    except Stay.DoesNotExist:
        raise ValidationError({
            "stay": "Stay not found or access denied."
        })

    # Only active stays can enter notice period
    if stay.status != Stay.Status.ACTIVE:
        raise ValidationError({
            "status": "Only active stays can enter notice period."
        })

    today = timezone.localdate()

    if expected_move_out_date < today:
        raise ValidationError({
            "expected_move_out_date":
                "Notice checkout date cannot be in the past."
        })

    if expected_move_out_date < stay.move_in_date:
        raise ValidationError({
            "expected_move_out_date":
                "Checkout date cannot be before move-in date."
        })

    stay.expected_move_out_date = expected_move_out_date
    stay.status = Stay.Status.NOTICE_PERIOD

    stay.save(
        update_fields=[
            "expected_move_out_date",
            "status",
            "updated_at"
        ]
    )

    return stay


