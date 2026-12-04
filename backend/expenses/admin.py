
from django.contrib import admin
from .models import ExpenseCategory, Expense


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "property",
        "is_active",
        "created_at",
    )

    list_filter = (
        "property",
        "is_active",
    )

    search_fields = (
        "name",
        "property__name",
    )


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):

    list_display = (
        "property",
        "category",
        "amount",
        "expense_date",
        "payment_method",
        "created_by",
    )

    list_filter = (
        "property",
        "category",
        "payment_method",
        "expense_date",
    )

    search_fields = (
        "description",
        "reference_number",
        "property__name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )
