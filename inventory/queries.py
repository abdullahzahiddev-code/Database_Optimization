"""Unoptimized vs Optimized ORM query examples for Inventory."""
from decimal import Decimal
from django.db import transaction
from django.db.models import Avg, Count, F, Sum
from .models import Category, InventoryStock, Product


def get_products_unoptimized(limit: int = 100) -> list[dict]:
    """
    UNOPTIMIZED: Triggers N+1 queries!
    1 query for products + N queries for p.category + N queries for p.stock.
    Also loads the full `description` text column unnecessarily.
    """
    products = list(Product.objects.all().order_by("-created_at")[:limit])
    results = []
    for p in products:
        try:
            stock_qty = p.stock.quantity
        except InventoryStock.DoesNotExist:
            stock_qty = 0
        results.append(
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category.name,
                "price": float(p.price),
                "stock_quantity": stock_qty,
            }
        )
    return results


def get_products_optimized(limit: int = 100) -> list[dict]:
    """
    OPTIMIZED: Uses select_related('category', 'stock') and only()
    to fetch all required fields in a single SQL JOIN query.
    """
    qs = (
        Product.objects.select_related("category", "stock")
        .only(
            "id",
            "sku",
            "name",
            "price",
            "created_at",
            "category__id",
            "category__name",
            "stock__quantity",
        )
        .order_by("-created_at")[:limit]
    )
    results = []
    for p in qs:
        try:
            stock_qty = p.stock.quantity
        except InventoryStock.DoesNotExist:
            stock_qty = 0
        results.append(
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category.name,
                "price": float(p.price),
                "stock_quantity": stock_qty,
            }
        )
    return results


def get_category_summary_unoptimized() -> list[dict]:
    """
    UNOPTIMIZED: Loops through categories and executes separate COUNT/SUM queries per category.
    """
    summaries = []
    for cat in Category.objects.all():
        products = list(cat.products.all())
        count = len(products)
        avg_price = round(sum(float(p.price) for p in products) / count, 2) if count else 0.0
        summaries.append(
            {
                "id": cat.id,
                "name": cat.name,
                "product_count": count,
                "avg_price": avg_price,
            }
        )
    return summaries


def get_category_summary_optimized() -> list[dict]:
    """
    OPTIMIZED: Uses database-level annotate() + values() in a single SQL GROUP BY query.
    """
    rows = (
        Category.objects.annotate(
            product_count=Count("products"),
            avg_price=Avg("products__price"),
            total_stock=Sum("products__stock__quantity"),
        )
        .values("id", "name", "slug", "product_count", "avg_price", "total_stock")
        .order_by("name")
    )
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "slug": r["slug"],
            "product_count": r["product_count"] or 0,
            "avg_price": round(float(r["avg_price"] or 0), 2),
            "total_stock": r["total_stock"] or 0,
        }
        for r in rows
    ]


def get_low_stock_products_values_list(threshold: int = 10, limit: int = 50) -> list[tuple]:
    """Demonstrates values_list() for lightweight tuple retrieval without model instantiation."""
    return list(
        InventoryStock.objects.filter(quantity__lte=threshold)
        .select_related("product")
        .values_list("product__sku", "product__name", "quantity", "reorder_level")
        .order_by("quantity")[:limit]
    )


def bulk_adjust_category_prices(category_id: int, multiplier: Decimal) -> int:
    """Demonstrates bulk_update() instead of calling .save() in a loop."""
    products = list(Product.objects.filter(category_id=category_id).only("id", "price"))
    for p in products:
        p.price = (p.price * multiplier).quantize(Decimal("0.01"))
    with transaction.atomic():
        Product.objects.bulk_update(products, ["price"], batch_size=500)
    return len(products)
