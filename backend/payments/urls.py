
from django.urls import path

from payments.views import (OwnerManualPaymentCreateView, OwnerMonthlyCollectionView, OwnerPaymentDetailView, OwnerPaymentListView, OwnerRefundListView, OwnerRefundDetailView,OwnerRefundCreateView,OwnerRefundCancelView,)
from payments.views import (OwnerInvoiceListView,OwnerInvoiceDetailView,OwnerInvoiceGenerateView,)


urlpatterns = [
    path("refunds/", OwnerRefundListView.as_view(),name="owner-refund-list",),
    path("refunds/create/", OwnerRefundCreateView.as_view(), name="owner-refund-create",),
    path("refunds/<int:pk>/",OwnerRefundDetailView.as_view(),name="owner-refund-detail",),
    path("refunds/<int:pk>/cancel/",OwnerRefundCancelView.as_view(),name="owner-refund-cancel",),
    path("invoices/",OwnerInvoiceListView.as_view(),name="owner-invoice-list",),
    path("invoices/generate/",OwnerInvoiceGenerateView.as_view(),name="owner-invoice-generate",),
    path("invoices/<int:pk>/",OwnerInvoiceDetailView.as_view(),name="owner-invoice-detail",),
    path( "",OwnerPaymentListView.as_view(),name="owner-payment-list",),
    path("manual/",OwnerManualPaymentCreateView.as_view(),name="owner-manual-payment-create",),
    path("<int:pk>/",OwnerPaymentDetailView.as_view(),name="owner-payment-detail",),
    path("analytics/monthly-collection/",OwnerMonthlyCollectionView.as_view(),name="owner-monthly-collection",),
]
