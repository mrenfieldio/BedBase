
import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def get_month_dates(billing_month):
    """
    Return the first and last dates of a billing month.

    billing_month must be the first day of the month.
    """

    if not isinstance(billing_month, date):
        raise ValueError("billing_month must be a date.")

    if billing_month.day != 1:
        raise ValueError(
            "billing_month must be the first day of the month."
        )

    last_day = calendar.monthrange(
        billing_month.year,
        billing_month.month
    )[1]

    month_start = billing_month
    month_end = date(
        billing_month.year,
        billing_month.month,
        last_day
    )

    return month_start, month_end


def calculate_prorated_rent(
    monthly_rent,
    billing_month,
    charge_from,
    charge_through=None
):
    """
    Calculate rent for the portion of a calendar month
    during which the resident is contractually chargeable.

    Both charge_from and charge_through are inclusive.

    If charge_through is None, the resident is considered
    chargeable through the end of the billing month.
    """

    monthly_rent = Decimal(str(monthly_rent))

    if monthly_rent <= ZERO:
        raise ValueError("Monthly rent must be greater than zero.")

    month_start, month_end = get_month_dates(billing_month)

    if charge_from > month_end:
        return ZERO

    if charge_through is None:
        charge_through = month_end

    if charge_from > charge_through:
        raise ValueError(
            "Charge-through date cannot be before charge-from date."
        )

    period_start = max(charge_from, month_start)
    period_end = min(charge_through, month_end)

    if period_start > period_end:
        return ZERO

    chargeable_days = (period_end - period_start).days + 1

    days_in_month = month_end.day

    daily_rent = monthly_rent / Decimal(days_in_month)

    prorated_rent = daily_rent * Decimal(chargeable_days)

    return prorated_rent.quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )


def calculate_invoice_due_date(billing_month, rent_due_day):
    """
    Calculate the invoice due date using the property's
    configured rent_due_day.
    """

    _, month_end = get_month_dates(billing_month)

    if rent_due_day is None:
        raise ValueError(
            "Rent due day must be configured for this property."
        )

    if not 1 <= rent_due_day <= 28:
        raise ValueError(
            "Rent due day must be between 1 and 28."
        )

    return date(
        billing_month.year,
        billing_month.month,
        rent_due_day
    )
