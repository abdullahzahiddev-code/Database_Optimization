"""Unoptimized vs Optimized ORM query examples for Orders."""
from django.db.models import Count, Prefetch, Sum
from .models import Order, OrderItem


def get_orders_unoptimized(limit: int = 50) -> list[dict]:
    """
    UNOPTIMIZED: Triggers severe N+1 queries!
    1 query for orders + N queries for customer + N queries for items
    + M queries for each item's product.
    """
    orders = list(Order.objects.all().order_by("-created_at")[:limit])
    results = []
    for order in orders:
        items_data = []
        for item in order.items.all():
            items_data.append(
                {
                    "sku": item.product.sku,
                    "product_name": item.product.name,
                    "quantity": item.quantity,
                    "unit_price": float(item.unit_price),
                }
            )
        results.append(
            {
                "id": order.id,
                "order_number": order.order_number,
                "customer_email": order.customer.email,
                "status": order.status,
                "total_amount": float(order.total_amount),
                "items": items_data,
            }
        )
    return results


def get_orders_optimized(limit: int = 50) -> list[dict]:
    """
    OPTIMIZED: Uses select_related('customer'), defer('notes'),
    and prefetch_related(Prefetch('items', ...)) to fetch everything in 2 queries!
    """
    items_qs = OrderItem.objects.select_related("product").only(
        "id",
        "order_id",
        "quantity",
        "unit_price",
        "product__id",
        "product__sku",
        "product__name",
    )
    orders = (
        Order.objects.select_related("customer")
        .defer("notes")
        .prefetch_related(Prefetch("items", queryset=items_qs))
        .order_by("-created_at")[:limit]
    )
    results = []
    for order in orders:
        items_data = [
            {
                "sku": item.product.sku,
                "product_name": item.product.name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price),
            }
            for item in order.items.all()
        ]
        results.append(
            {
                "id": order.id,
                "order_number": order.order_number,
                "customer_email": order.customer.email,
                "status": order.status,
                "total_amount": float(order.total_amount),
                "items": items_data,
            }
        )
    return results


def get_order_status_breakdown() -> list[dict]:
    """Single-query aggregation by indexed `status` column."""
    return list(
        Order.objects.values("status")
        .annotate(order_count=Count("id"), revenue=Sum("total_amount"))
        .order_by("status")
    )
