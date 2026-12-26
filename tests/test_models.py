from decimal import Decimal
from django.db import IntegrityError, connection, transaction
from django.test import TestCase

from customers.models import Customer
from inventory.models import Category, InventoryStock, Product
from orders.models import Order, OrderItem
from performance.explain import get_query_plan


class ModelConstraintsAndIndexTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Electronics", slug="electronics")
        self.product = Product.objects.create(
            category=self.category,
            name="Test Laptop",
            sku="SKU-TEST-001",
            price=Decimal("999.99"),
            cost_price=Decimal("700.00"),
        )
        self.stock = InventoryStock.objects.create(
            product=self.product,
            quantity=25,
            reorder_level=5,
        )
        self.customer = Customer.objects.create(
            first_name="Ada",
            last_name="Lovelace",
            email="ada@example.com",
        )
        self.order = Order.objects.create(
            order_number="ORD-TEST-001",
            customer=self.customer,
            status=Order.STATUS_PENDING,
            total_amount=Decimal("999.99"),
        )

    def test_unique_sku_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.create(
                    category=self.category,
                    name="Duplicate SKU",
                    sku="SKU-TEST-001",
                    price=Decimal("10.00"),
                )

    def test_non_negative_price_check_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.create(
                    category=self.category,
                    name="Negative Price",
                    sku="SKU-NEG-001",
                    price=Decimal("-5.00"),
                )

    def test_unique_order_product_constraint(self):
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            quantity=1,
            unit_price=self.product.price,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                OrderItem.objects.create(
                    order=self.order,
                    product=self.product,
                    quantity=2,
                    unit_price=self.product.price,
                )

    def test_meta_indexes_declared(self):
        product_index_names = {idx.name for idx in Product._meta.indexes}
        self.assertIn("idx_product_name", product_index_names)
        self.assertIn("idx_product_sku", product_index_names)
        self.assertIn("idx_product_cat_active", product_index_names)
        self.assertIn("idx_product_created_desc", product_index_names)

        order_index_names = {idx.name for idx in Order._meta.indexes}
        self.assertIn("idx_order_status", order_index_names)
        self.assertIn("idx_order_status_created", order_index_names)

        customer_index_names = {idx.name for idx in Customer._meta.indexes}
        self.assertIn("idx_customer_email", customer_index_names)

    def test_explain_query_plan_uses_index_on_sqlite(self):
        if connection.vendor != "sqlite":
            self.skipTest("SQLite EXPLAIN QUERY PLAN check")
        plan = get_query_plan(
            "SELECT id, name FROM inventory_product WHERE sku = %s",
            ("SKU-TEST-001",),
        )
        details = " ".join(str(row) for row in plan["plan"])
        self.assertIn("INDEX", details.upper())
