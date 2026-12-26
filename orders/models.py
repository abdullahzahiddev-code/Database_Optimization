from django.db import models
from django.db.models import Q
from customers.models import Customer
from inventory.models import Product


class Order(models.Model):
    """Customer order with status and timestamp indexes."""

    STATUS_PENDING = "pending"
    STATUS_PROCESSING = "processing"
    STATUS_SHIPPED = "shipped"
    STATUS_DELIVERED = "delivered"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_SHIPPED, "Shipped"),
        (STATUS_DELIVERED, "Delivered"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    order_number = models.CharField(max_length=40, unique=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"], name="idx_order_status"),
            models.Index(fields=["-created_at"], name="idx_order_created_desc"),
            models.Index(fields=["status", "-created_at"], name="idx_order_status_created"),
            models.Index(fields=["customer", "-created_at"], name="idx_order_cust_created"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_amount__gte=0),
                name="chk_order_total_non_neg",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.order_number} ({self.status})"


class OrderItem(models.Model):
    """Line item linking an Order and a Product."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="order_items",
    )
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        indexes = [
            models.Index(fields=["order", "product"], name="idx_orderitem_order_prod"),
        ]
        constraints = [
            models.UniqueConstraint(fields=["order", "product"], name="uniq_order_product"),
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="chk_orderitem_qty_pos",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name="chk_orderitem_price_non_neg",
            ),
        ]

    @property
    def line_total(self):
        return self.quantity * self.unit_price

    def __str__(self) -> str:
        return f"{self.order.order_number} - {self.product.sku} x {self.quantity}"
