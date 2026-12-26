from django.db import models
from django.db.models import Q


class Category(models.Model):
    """Product category with indexed name and unique slug."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"], name="idx_category_name"),
        ]

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Inventory product with B-tree indexes on high-selectivity and filter columns."""

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=64, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["name"], name="idx_product_name"),
            models.Index(fields=["sku"], name="idx_product_sku"),
            models.Index(fields=["category", "is_active"], name="idx_product_cat_active"),
            models.Index(fields=["-created_at"], name="idx_product_created_desc"),
            models.Index(fields=["price"], name="idx_product_price"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gte=0),
                name="chk_product_price_non_neg",
            ),
            models.CheckConstraint(
                condition=Q(cost_price__gte=0),
                name="chk_product_cost_non_neg",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.sku} - {self.name}"


class InventoryStock(models.Model):
    """One-to-One stock tracking per product."""

    product = models.OneToOneField(
        Product,
        on_delete=models.CASCADE,
        related_name="stock",
    )
    quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=10)
    warehouse_location = models.CharField(max_length=100, default="WH-MAIN")
    last_restocked_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Inventory Stocks"
        indexes = [
            models.Index(fields=["quantity"], name="idx_stock_quantity"),
            models.Index(fields=["warehouse_location"], name="idx_stock_warehouse"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=0),
                name="chk_stock_qty_non_neg",
            ),
        ]

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.reorder_level

    def __str__(self) -> str:
        return f"{self.product.sku}: {self.quantity} units ({self.warehouse_location})"
