from decimal import Decimal
from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from customers.models import Customer
from inventory.models import Category, InventoryStock, Product
from inventory.queries import (
    bulk_adjust_category_prices,
    get_category_summary_optimized,
    get_category_summary_unoptimized,
    get_products_optimized,
    get_products_unoptimized,
)
from orders.models import Order, OrderItem
from orders.queries import get_orders_optimized, get_orders_unoptimized
from performance.benchmarks import run_all_benchmarks
from performance.cache_utils import (
    CACHE_KEY_CATEGORIES,
    CACHE_KEY_DASHBOARD_STATS,
    get_cache_metrics,
    reset_cache_metrics,
    tracked_cache_get,
    tracked_cache_set,
)
from performance.models import BenchmarkRun


class QueryOptimizationAndCacheTests(TestCase):
    def setUp(self):
        cache.clear()
        reset_cache_metrics()
        self.cat1 = Category.objects.create(name="Cat A", slug="cat-a")
        self.cat2 = Category.objects.create(name="Cat B", slug="cat-b")
        self.customer = Customer.objects.create(
            first_name="Alan",
            last_name="Turing",
            email="alan@example.com",
        )

        self.products = []
        for i in range(15):
            cat = self.cat1 if i % 2 == 0 else self.cat2
            p = Product.objects.create(
                category=cat,
                name=f"Product {i}",
                sku=f"SKU-OPT-{i:03d}",
                price=Decimal("20.00"),
                cost_price=Decimal("10.00"),
            )
            InventoryStock.objects.create(product=p, quantity=10 + i)
            self.products.append(p)

        for i in range(5):
            o = Order.objects.create(
                order_number=f"ORD-OPT-{i:03d}",
                customer=self.customer,
                status=Order.STATUS_PENDING,
                total_amount=Decimal("40.00"),
            )
            OrderItem.objects.create(
                order=o,
                product=self.products[i],
                quantity=2,
                unit_price=Decimal("20.00"),
            )

    def test_products_optimized_eliminates_n_plus_one(self):
        with CaptureQueriesContext(connection) as unopt_ctx:
            get_products_unoptimized(limit=15)
        with CaptureQueriesContext(connection) as opt_ctx:
            get_products_optimized(limit=15)

        self.assertGreater(len(unopt_ctx.captured_queries), 10)
        self.assertEqual(len(opt_ctx.captured_queries), 1)

    def test_orders_optimized_eliminates_n_plus_one(self):
        with CaptureQueriesContext(connection) as unopt_ctx:
            get_orders_unoptimized(limit=5)
        with CaptureQueriesContext(connection) as opt_ctx:
            get_orders_optimized(limit=5)

        self.assertGreater(len(unopt_ctx.captured_queries), 5)
        self.assertEqual(len(opt_ctx.captured_queries), 2)

    def test_category_aggregation_optimized_single_query(self):
        with CaptureQueriesContext(connection) as unopt_ctx:
            get_category_summary_unoptimized()
        with CaptureQueriesContext(connection) as opt_ctx:
            get_category_summary_optimized()

        self.assertGreater(len(unopt_ctx.captured_queries), 1)
        self.assertEqual(len(opt_ctx.captured_queries), 1)

    def test_bulk_update_prices(self):
        updated = bulk_adjust_category_prices(self.cat1.id, Decimal("1.10"))
        self.assertGreater(updated, 0)
        refreshed = Product.objects.filter(category=self.cat1).first()
        self.assertEqual(refreshed.price, Decimal("22.00"))

    def test_cache_hit_miss_and_invalidation(self):
        # Miss then Set then Hit
        self.assertIsNone(tracked_cache_get(CACHE_KEY_CATEGORIES))
        tracked_cache_set(CACHE_KEY_CATEGORIES, [{"name": "Cat A"}], timeout=60)
        self.assertEqual(tracked_cache_get(CACHE_KEY_CATEGORIES), [{"name": "Cat A"}])

        metrics = get_cache_metrics()
        self.assertEqual(metrics["misses"], 1)
        self.assertEqual(metrics["hits"], 1)

        # Invalidation via signal on Product save
        tracked_cache_set(CACHE_KEY_DASHBOARD_STATS, {"total_products": 15}, timeout=60)
        self.assertIsNotNone(cache.get(CACHE_KEY_DASHBOARD_STATS))
        Product.objects.create(
            category=self.cat1,
            name="Trigger Invalidation",
            sku="SKU-INV-999",
            price=Decimal("50.00"),
        )
        self.assertIsNone(cache.get(CACHE_KEY_DASHBOARD_STATS))

    def test_benchmark_runner_persists_measured_results(self):
        results = run_all_benchmarks(save=True)
        self.assertIn("products", results)
        self.assertIn("orders", results)
        self.assertIn("categories", results)
        self.assertIn("caching", results)
        self.assertEqual(BenchmarkRun.objects.count(), 4)
        self.assertLess(
            results["products"]["optimized_queries"],
            results["products"]["unoptimized_queries"],
        )
