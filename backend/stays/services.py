
from django.db import transaction
from django.db.models import Q
from rest_framework.exceptions import ValidationError
from .models import Stay, StayNotice
from pg_rooms.models import Bed
from residents.models import ResidentProfile
from properties.models import PGProperty
from django.utils import timezone
from payments.models import FinancialAuditLog
from datetime import timedelta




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
    bed.status = Bed.Status.RESERVED
    bed.save(update_fields=["status"])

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

    if bed.status != Bed.Status.RESERVED:
        raise ValidationError("Bed is not reserved for this resident.")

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

    # Validate owner-approved early release, if one exists.
    if stay.status == Stay.Status.NOTICE_PERIOD:

        approved_notice = StayNotice.objects.select_for_update().filter(
            stay=stay,
            status=StayNotice.Status.APPROVED
        ).order_by("-created_at").first()

        if (
            approved_notice
            and approved_notice.approved_release_date
            and checkout_date < approved_notice.approved_release_date
        ):
            raise ValidationError({
                "actual_move_out_date": (
                    "Checkout cannot be before the owner-approved "
                    "early release date."
                )
            })

    bed = Bed.objects.select_for_update().get(pk=stay.bed_id)

    # Complete the current stay.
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
    if bed.status not in [
        Bed.Status.MAINTENANCE,
        Bed.Status.INACTIVE
    ]:

        other_stays = Stay.objects.filter(
            bed=bed
        ).exclude(
            pk=stay.pk
        )

        # Another resident is currently occupying the bed.
        other_active_stay = other_stays.filter(
            status__in=[
                Stay.Status.ACTIVE,
                Stay.Status.NOTICE_PERIOD
            ]
        ).exists()

        # Another resident has a reservation for this bed.
        other_reserved_stay = other_stays.filter(
            status=Stay.Status.RESERVED
        ).exists()

        if other_active_stay:
            bed.status = Bed.Status.OCCUPIED

        elif other_reserved_stay:
            bed.status = Bed.Status.RESERVED

        else:
            bed.status = Bed.Status.AVAILABLE

        bed.save(
            update_fields=[
                "status",
                "updated_at"
            ]
        )

    return stay



def calculate_stay_chargeable_through_date(*, stay, checkout_date):
    """
    Calculate the final date through which rent is chargeable.

    Actual checkout and contractual rent liability
    are treated separately.
    """

    if not checkout_date:
        raise ValidationError({
            "checkout_date": "Checkout date is required."
        })

    if checkout_date < stay.move_in_date:
        raise ValidationError({
            "checkout_date": "Checkout date cannot be before move-in date."
        })

    approved_notice = StayNotice.objects.filter(
        stay=stay,
        status=StayNotice.Status.APPROVED
    ).order_by("-created_at").first()

    # No approved notice: charge through actual checkout.
    if not approved_notice:
        return checkout_date

    # Approved early release: use the approved date,
    # unless the resident physically checks out later.
    if approved_notice.approved_release_date:
        return max(
            checkout_date,
            approved_notice.approved_release_date
        )

    # No early release: contractual notice end applies.
    return max(
        checkout_date,
        approved_notice.notice_end_date
    )


@transaction.atomic
def approve_stay_notice(*, notice_id, owner):

    try:
        notice = StayNotice.objects.select_related(
            "stay",
            "stay__property"
        ).get(
            id=notice_id,
            stay__property__owner=owner
        )
    except StayNotice.DoesNotExist:
        raise ValidationError({
            "notice": "Notice not found or access denied."
        })

    # Lock the Stay first.
    stay = Stay.objects.select_for_update().get(
        pk=notice.stay_id
    )

    # Lock and reload the notice.
    notice = StayNotice.objects.select_for_update().get(
        pk=notice_id
    )

    if notice.status != StayNotice.Status.SUBMITTED:
        raise ValidationError({
            "status": "Only submitted notices can be approved."
        })

    if stay.status != Stay.Status.NOTICE_PERIOD:
        raise ValidationError({
            "stay": "The stay is not currently in notice period."
        })

    notice.status = StayNotice.Status.APPROVED
    notice.approved_by = owner
    notice.approved_at = timezone.now()

    notice.save(
        update_fields=[
            "status",
            "approved_by",
            "approved_at",
            "updated_at"
        ]
    )

    FinancialAuditLog.objects.create(
        actor=owner,
        action=FinancialAuditLog.Action.STAY_NOTICE_APPROVED,
        object_type="StayNotice",
        object_id=str(notice.id),
        before_data={
            "status": StayNotice.Status.SUBMITTED
        },
        after_data={
            "status": StayNotice.Status.APPROVED,
            "approved_by": owner.id,
            "approved_at": notice.approved_at.isoformat()
        }
    )

    return notice


@transaction.atomic
def reject_stay_notice(
    *,
    notice_id,
    owner,
    rejection_reason
):

    if not rejection_reason or not rejection_reason.strip():
        raise ValidationError({
            "rejection_reason": "A rejection reason is required."
        })

    try:
        notice = StayNotice.objects.select_related(
            "stay",
            "stay__property"
        ).get(
            id=notice_id,
            stay__property__owner=owner
        )
    except StayNotice.DoesNotExist:
        raise ValidationError({
            "notice": "Notice not found or access denied."
        })

    # Lock the Stay first.
    stay = Stay.objects.select_for_update().get(
        pk=notice.stay_id
    )

    # Lock and reload the notice.
    notice = StayNotice.objects.select_for_update().get(
        pk=notice_id
    )

    if notice.status != StayNotice.Status.SUBMITTED:
        raise ValidationError({
            "status": "Only submitted notices can be rejected."
        })

    if stay.status != Stay.Status.NOTICE_PERIOD:
        raise ValidationError({
            "stay": "The stay is not currently in notice period."
        })

    notice.status = StayNotice.Status.REJECTED
    notice.rejection_reason = rejection_reason.strip()

    notice.save(
        update_fields=[
            "status",
            "rejection_reason",
            "updated_at"
        ]
    )

    stay.status = Stay.Status.ACTIVE
    stay.save(
        update_fields=["status", "updated_at"]
    )

    FinancialAuditLog.objects.create(
        actor=owner,
        action=FinancialAuditLog.Action.STAY_NOTICE_REJECTED,
        object_type="StayNotice",
        object_id=str(notice.id),
        before_data={
            "notice_status": StayNotice.Status.SUBMITTED,
            "stay_status": Stay.Status.NOTICE_PERIOD
        },
        after_data={
            "notice_status": StayNotice.Status.REJECTED,
            "stay_status": Stay.Status.ACTIVE,
            "rejection_reason": notice.rejection_reason
        },
        reason=notice.rejection_reason
    )

    return notice

@transaction.atomic
def submit_stay_notice(
    *,
    stay_id,
    resident_user,
    desired_move_out_date=None
):
    today = timezone.localdate()

    # Lock the resident's stay.
    try:
        stay = Stay.objects.select_for_update().select_related(
            "property",
            "resident__user"
        ).get(
            id=stay_id,
            resident__user=resident_user,
            resident__user__account_type="RESIDENT",
            resident__user__is_active=True
        )
    except Stay.DoesNotExist:
        raise ValidationError({
            "stay": "Stay not found or you do not have access to it."
        })

    if stay.status != Stay.Status.ACTIVE:
        raise ValidationError({
            "status": "Only active stays can submit a notice."
        })

    if not stay.notice_period_days:
        raise ValidationError({
            "notice_period_days": (
                "The contractual notice period is not configured "
                "for this stay. Please contact the property owner."
            )
        })

    if stay.notice_period_days < 1:
        raise ValidationError({
            "notice_period_days": "Notice period must be at least one day."
        })

    if desired_move_out_date:
        if desired_move_out_date < today:
            raise ValidationError({
                "desired_move_out_date":
                    "Requested move-out date cannot be in the past."
            })

        if desired_move_out_date < stay.move_in_date:
            raise ValidationError({
                "desired_move_out_date":
                    "Move-out date cannot be before move-in."
            })

    existing_notice = StayNotice.objects.filter(
        stay=stay,
        status__in=[
            StayNotice.Status.SUBMITTED,
            StayNotice.Status.APPROVED
        ]
    ).exists()

    if existing_notice:
        raise ValidationError({
            "notice": "An active notice already exists for this stay."
        })

    # Notice date counts as day one.
    notice_end_date = today + timedelta(
        days=stay.notice_period_days - 1
    )

    notice = StayNotice.objects.create(
        stay=stay,
        notice_date=today,
        desired_move_out_date=desired_move_out_date,
        required_notice_days=stay.notice_period_days,
        notice_end_date=notice_end_date,
        status=StayNotice.Status.SUBMITTED
    )

    stay.status = Stay.Status.NOTICE_PERIOD
    stay.save(update_fields=["status", "updated_at"])

    FinancialAuditLog.objects.create(
        actor=resident_user,
        action=FinancialAuditLog.Action.STAY_NOTICE_SUBMITTED,
        object_type="StayNotice",
        object_id=str(notice.id),
        before_data={
            "stay_status": Stay.Status.ACTIVE
        },
        after_data={
            "stay_status": Stay.Status.NOTICE_PERIOD,
            "notice_date": today.isoformat(),
            "notice_end_date": notice_end_date.isoformat(),
            "required_notice_days": stay.notice_period_days,
            "desired_move_out_date": (
                desired_move_out_date.isoformat()
                if desired_move_out_date else None
            )
        }
    )

    return notice

@transaction.atomic
def approve_early_release(
    *,
    notice_id,
    owner,
    approved_release_date,
    reason
):
    if not reason or not reason.strip():
        raise ValidationError({
            "reason": "An early release reason is required."
        })

    # Find the notice belonging to this owner.
    try:
        notice = StayNotice.objects.select_related(
            "stay",
            "stay__property"
        ).get(
            id=notice_id,
            stay__property__owner=owner
        )
    except StayNotice.DoesNotExist:
        raise ValidationError({
            "notice": "Notice not found or access denied."
        })

    # Lock the Stay first.
    stay = Stay.objects.select_for_update().get(
        pk=notice.stay_id
    )

    # Lock and reload the notice.
    notice = StayNotice.objects.select_for_update().get(
        pk=notice_id
    )

    if notice.status != StayNotice.Status.APPROVED:
        raise ValidationError({
            "status": "Only approved notices can receive early release."
        })

    if stay.status != Stay.Status.NOTICE_PERIOD:
        raise ValidationError({
            "stay": "The stay is not currently in notice period."
        })

    if notice.approved_release_date:
        raise ValidationError({
            "approved_release_date": (
                "An early release has already been approved."
            )
        })

    if approved_release_date < notice.notice_date:
        raise ValidationError({
            "approved_release_date": (
                "Release date cannot be before the notice date."
            )
        })

    if approved_release_date >= notice.notice_end_date:
        raise ValidationError({
            "approved_release_date": (
                "Early release date must be before the contractual "
                "notice end date."
            )
        })

    notice.approved_release_date = approved_release_date
    notice.early_release_reason = reason.strip()
    notice.early_release_approved_by = owner
    notice.early_release_approved_at = timezone.now()

    notice.full_clean()

    notice.save(
        update_fields=[
        "approved_release_date",
        "early_release_reason",
        "early_release_approved_by",
        "early_release_approved_at",
        "updated_at"
    ]
    )

    FinancialAuditLog.objects.create(
        actor=owner,
        action=FinancialAuditLog.Action.EARLY_RELEASE_APPROVED,
        object_type="StayNotice",
        object_id=str(notice.id),
        before_data={
            "approved_release_date": None,
            "notice_end_date": notice.notice_end_date.isoformat()
        },
        after_data={
            "approved_release_date": str(notice.approved_release_date),
            "early_release_reason": notice.early_release_reason,
            "early_release_approved_by": owner.id,
            "early_release_approved_at": (
                notice.early_release_approved_at.isoformat()
            ),
        },
        reason=notice.early_release_reason
    )

    return notice


@transaction.atomic
def waive_notice_rent(
    *,
    notice_id,
    owner,
    waived_amount,
    reason
):
    from decimal import Decimal

    if not reason or not reason.strip():
        raise ValidationError({
            "reason": "A waiver reason is required."
        })

    try:
        amount = Decimal(str(waived_amount))
    except (TypeError, ValueError):
        raise ValidationError({
            "waived_amount": "Enter a valid waiver amount."
        })

    if not amount.is_finite() or amount <= Decimal("0.00"):
        raise ValidationError({
            "waived_amount": "Waiver amount must be greater than zero."
        })

    try:
        notice = StayNotice.objects.select_related(
            "stay",
            "stay__property"
        ).get(
            id=notice_id,
            stay__property__owner=owner
        )
    except StayNotice.DoesNotExist:
        raise ValidationError({
            "notice": "Notice not found or access denied."
        })

    # Lock the Stay first.
    Stay.objects.select_for_update().get(
        pk=notice.stay_id
    )

    # Lock and reload the notice.
    notice = StayNotice.objects.select_for_update().get(
        pk=notice_id
    )

    if notice.status != StayNotice.Status.APPROVED:
        raise ValidationError({
            "status": "Only approved notices can receive a rent waiver."
        })

    if notice.rent_waived:
        raise ValidationError({
            "rent_waived": "Rent has already been waived for this notice."
        })

    if amount.as_tuple().exponent < -2:
        raise ValidationError({
            "waived_amount": "Waiver amount cannot have more than two decimal places."
        })

    notice.rent_waived = True
    notice.waived_amount = amount
    notice.waiver_reason = reason.strip()
    notice.waived_by = owner
    notice.waived_at = timezone.now()

    notice.full_clean()

    notice.save(
        update_fields=[
            "rent_waived",
            "waived_amount",
            "waiver_reason",
            "waived_by",
            "waived_at",
            "updated_at"
        ]
    )

    FinancialAuditLog.objects.create(
        actor=owner,
        action=FinancialAuditLog.Action.NOTICE_RENT_WAIVED,
        object_type="StayNotice",
        object_id=str(notice.id),
        before_data={
            "rent_waived": False,
            "waived_amount": "0.00"
        },
        after_data={
            "rent_waived": True,
            "waived_amount": str(amount),
            "waiver_reason": notice.waiver_reason,
            "waived_by": owner.id
        },
        reason=notice.waiver_reason
    )

    return notice



@transaction.atomic
def cancel_reserved_stay(*, stay_id, owner):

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

    # Only reserved stays can be cancelled.
    if stay.status != Stay.Status.RESERVED:
        raise ValidationError({
            "status": "Only reserved stays can be cancelled."
        })

    # Lock the bed before updating its status.
    bed = Bed.objects.select_for_update().get(
        pk=stay.bed_id
    )

    # Preserve the stay record and its history.
    stay.status = Stay.Status.CANCELLED
    stay.save(
        update_fields=[
            "status",
            "updated_at"
        ]
    )

    # Preserve maintenance and inactive bed statuses.
    if bed.status not in [
        Bed.Status.MAINTENANCE,
        Bed.Status.INACTIVE
    ]:

        other_stays = Stay.objects.filter(
            bed=bed
        ).exclude(
            pk=stay.pk
        )

        other_active_stay = other_stays.filter(
            status__in=[
                Stay.Status.ACTIVE,
                Stay.Status.NOTICE_PERIOD
            ]
        ).exists()

        other_reserved_stay = other_stays.filter(
            status=Stay.Status.RESERVED
        ).exists()

        if other_active_stay:
            bed.status = Bed.Status.OCCUPIED

        elif other_reserved_stay:
            bed.status = Bed.Status.RESERVED

        else:
            bed.status = Bed.Status.AVAILABLE

        bed.save(
            update_fields=[
                "status",
                "updated_at"
            ]
        )

    return stay

