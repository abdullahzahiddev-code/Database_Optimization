from django.db.models import Prefetch
from rest_framework import viewsets
from .models import Order, OrderItem
from .serializers import OrderSerializer


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Optimized Order API:
    Uses select_related('customer'), defer('notes'), and
    prefetch_related(Prefetch('items', ...)) to eliminate N+1 queries.
    """

    serializer_class = OrderSerializer
    filterset_fields = ["status", "customer"]
    search_fields = ["order_number", "customer__email"]
    ordering_fields = ["created_at", "total_amount", "status"]
    ordering = ["-created_at"]

    def get_queryset(self):
        items_qs = OrderItem.objects.select_related("product").only(
            "id",
            "order_id",
            "product_id",
            "quantity",
            "unit_price",
            "product__id",
            "product__sku",
            "product__name",
        )
        return (
            Order.objects.select_related("customer")
            .defer("notes")
            .prefetch_related(Prefetch("items", queryset=items_qs))
        )
