from decimal import Decimal
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from customers.models import Customer
from inventory.models import Category, InventoryStock, Product
from orders.models import Order, OrderItem


class RestAPIAndDashboardTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.category = Category.objects.create(name="Accessories", slug="accessories")
        self.product = Product.objects.create(
            category=self.category,
            name="USB-C Hub",
            sku="SKU-API-001",
            price=Decimal("49.99"),
            cost_price=Decimal("25.00"),
        )
        InventoryStock.objects.create(product=self.product, quantity=100, reorder_level=15)
        self.customer = Customer.objects.create(
            first_name="Grace",
            last_name="Hopper",
            email="grace@example.com",
        )
        self.order = Order.objects.create(
            order_number="ORD-API-001",
            customer=self.customer,
            status=Order.STATUS_DELIVERED,
            total_amount=Decimal("49.99"),
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            quantity=1,
            unit_price=Decimal("49.99"),
        )

    def test_products_crud_endpoints(self):
        # List
        list_res = self.client.get("/api/products/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data["count"], 1)

        # Create
        create_res = self.client.post(
            "/api/products/",
            {
                "category": self.category.id,
                "name": "Mechanical Keyboard",
                "sku": "SKU-API-002",
                "price": "129.00",
                "cost_price": "70.00",
                "initial_stock": 40,
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        new_id = create_res.data["id"]

        # Retrieve
        detail_res = self.client.get(f"/api/products/{new_id}/")
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data["stock"]["quantity"], 40)

        # Update
        put_res = self.client.put(
            f"/api/products/{new_id}/",
            {
                "category": self.category.id,
                "name": "Mechanical Keyboard Pro",
                "sku": "SKU-API-002",
                "price": "149.00",
                "cost_price": "70.00",
            },
            format="json",
        )
        self.assertEqual(put_res.status_code, status.HTTP_200_OK)
        self.assertEqual(put_res.data["name"], "Mechanical Keyboard Pro")

        # Delete
        del_res = self.client.delete(f"/api/products/{new_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

    def test_product_negative_price_validation(self):
        res = self.client.post(
            "/api/products/",
            {
                "category": self.category.id,
                "name": "Invalid",
                "sku": "SKU-BAD-001",
                "price": "-10.00",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_categories_orders_and_dashboard_stats_endpoints(self):
        cat_res = self.client.get("/api/categories/")
        self.assertEqual(cat_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cat_res.data["count"], 1)

        ord_res = self.client.get("/api/orders/")
        self.assertEqual(ord_res.status_code, status.HTTP_200_OK)
        self.assertEqual(ord_res.data["count"], 1)

        stats_res = self.client.get("/api/dashboard/stats/")
        self.assertEqual(stats_res.status_code, status.HTTP_200_OK)
        self.assertEqual(stats_res.data["total_products"], 1)
        self.assertEqual(stats_res.data["total_orders"], 1)

    def test_performance_endpoints(self):
        slow_res = self.client.get("/api/performance/slow-query/")
        opt_res = self.client.get("/api/performance/optimized-query/")
        self.assertEqual(slow_res.status_code, status.HTTP_200_OK)
        self.assertEqual(opt_res.status_code, status.HTTP_200_OK)
        self.assertEqual(opt_res.data["query_count"], 1)

    def test_frontend_dashboard_pages_render(self):
        for route in [
            "dashboard",
            "products",
            "categories",
            "orders",
            "performance-monitoring",
            "query-optimization",
        ]:
            resp = self.client.get(reverse(route))
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
