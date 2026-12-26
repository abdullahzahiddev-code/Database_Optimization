"""Management command to seed realistic sample data using bulk_create()."""
import random
import time
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from customers.models import Customer
from inventory.models import Category, InventoryStock, Product
from orders.models import Order, OrderItem
from performance.cache_utils import invalidate_all_caches


class Command(BaseCommand):
    help = "Seed 10,000+ products, 2,000 customers, and 5,000+ orders using bulk_create()."

    def add_arguments(self, parser):
        parser.add_argument("--products", type=int, default=10000)
        parser.add_argument("--customers", type=int, default=2000)
        parser.add_argument("--orders", type=int, default=5000)
        parser.add_argument("--clear", action="store_true", help="Clear existing data before seeding")

    def handle(self, *args, **options):
        num_products = options["products"]
        num_customers = options["customers"]
        num_orders = options["orders"]

        start = time.perf_counter()

        if options["clear"]:
            self.stdout.write("Clearing existing data...")
            OrderItem.objects.all().delete()
            Order.objects.all().delete()
            InventoryStock.objects.all().delete()
            Product.objects.all().delete()
            Category.objects.all().delete()
            Customer.objects.all().delete()

        if Product.objects.exists() and not options["clear"]:
            self.stdout.write(self.style.WARNING("Database already has products. Use --clear to re-seed."))
            return

        with transaction.atomic():
            # 1. Categories
            category_names = [
                "Electronics", "Computer Hardware", "Networking", "Storage Devices",
                "Smart Home", "Audio & Video", "Office Supplies", "Furniture",
                "Industrial Tools", "Safety Equipment", "Automotive Parts", "Medical Supplies",
                "Packaging", "Lighting", "Power & Batteries", "Sensors & IoT",
                "Cables & Adapters", "Wearables", "Printers & Scanners", "Accessories",
            ]
            categories = Category.objects.bulk_create(
                [
                    Category(
                        name=name,
                        slug=slugify(name),
                        description=f"Inventory category for {name}",
                    )
                    for name in category_names
                ]
            )
            categories = list(Category.objects.all())
            self.stdout.write(f"Created {len(categories)} categories.")

            # 2. Products
            warehouses = ["WH-NORTH", "WH-SOUTH", "WH-EAST", "WH-WEST", "WH-MAIN"]
            products_to_create = []
            for i in range(1, num_products + 1):
                cat = categories[i % len(categories)]
                price = Decimal(f"{random.uniform(5.0, 950.0):.2f}")
                cost = (price * Decimal("0.65")).quantize(Decimal("0.01"))
                products_to_create.append(
                    Product(
                        category=cat,
                        name=f"{cat.name} Item {i:05d}",
                        sku=f"SKU-{i:06d}",
                        description=f"Detailed specification and warehouse handling notes for SKU-{i:06d}. " * 3,
                        price=price,
                        cost_price=cost,
                        is_active=(i % 20 != 0),
                    )
                )

            Product.objects.bulk_create(products_to_create, batch_size=1000)
            products = list(Product.objects.only("id", "price").order_by("id"))
            self.stdout.write(f"Created {len(products)} products.")

            # 3. Inventory Stock
            stocks = [
                InventoryStock(
                    product=p,
                    quantity=random.randint(0, 500),
                    reorder_level=random.randint(10, 35),
                    warehouse_location=warehouses[idx % len(warehouses)],
                )
                for idx, p in enumerate(products)
            ]
            InventoryStock.objects.bulk_create(stocks, batch_size=1000)
            self.stdout.write(f"Created {len(stocks)} inventory stock records.")

            # 4. Customers
            cities = ["New York", "Austin", "Seattle", "Chicago", "Denver", "Boston", "San Jose"]
            customers_to_create = [
                Customer(
                    first_name=f"First{i}",
                    last_name=f"Last{i}",
                    email=f"customer{i}@example.com",
                    phone=f"+1-555-{1000 + (i % 8999):04d}",
                    city=cities[i % len(cities)],
                    country="USA",
                )
                for i in range(1, num_customers + 1)
            ]
            Customer.objects.bulk_create(customers_to_create, batch_size=1000)
            customers = list(Customer.objects.only("id").order_by("id"))
            self.stdout.write(f"Created {len(customers)} customers.")

            # 5. Orders & OrderItems
            statuses = [s[0] for s in Order.STATUS_CHOICES]
            orders_to_create = []
            for i in range(1, num_orders + 1):
                cust = customers[i % len(customers)]
                orders_to_create.append(
                    Order(
                        order_number=f"ORD-{i:06d}",
                        customer=cust,
                        status=statuses[i % len(statuses)],
                        total_amount=Decimal("0.00"),
                        notes=f"Fulfillment instructions for order ORD-{i:06d}.",
                    )
                )
            Order.objects.bulk_create(orders_to_create, batch_size=1000)
            orders = list(Order.objects.only("id", "total_amount").order_by("id"))

            order_items_to_create = []
            orders_to_update = []
            num_prods = len(products)
            for idx, order in enumerate(orders):
                # 2 unique items per order
                p1 = products[(idx * 2) % num_prods]
                p2 = products[(idx * 2 + 1) % num_prods]
                q1 = random.randint(1, 5)
                q2 = random.randint(1, 3)

                order_items_to_create.append(
                    OrderItem(order=order, product=p1, quantity=q1, unit_price=p1.price)
                )
                if p2.id != p1.id:
                    order_items_to_create.append(
                        OrderItem(order=order, product=p2, quantity=q2, unit_price=p2.price)
                    )
                    order.total_amount = p1.price * q1 + p2.price * q2
                else:
                    order.total_amount = p1.price * q1
                orders_to_update.append(order)

            OrderItem.objects.bulk_create(order_items_to_create, batch_size=1000)
            Order.objects.bulk_update(orders_to_update, ["total_amount"], batch_size=1000)
            self.stdout.write(f"Created {len(orders)} orders and {len(order_items_to_create)} order items.")

        invalidate_all_caches()
        elapsed = round(time.perf_counter() - start, 2)
        self.stdout.write(self.style.SUCCESS(f"Seeding completed in {elapsed}s!"))
