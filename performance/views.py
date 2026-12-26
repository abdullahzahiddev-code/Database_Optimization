"""Frontend Django template views for the Smart Inventory Performance Dashboard."""
from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.shortcuts import render

from customers.models import Customer
from inventory.models import Category, Product
from inventory.queries import get_category_summary_optimized
from orders.models import Order, OrderItem
from .api_views import compute_dashboard_stats
from .cache_utils import (
    CACHE_KEY_DASHBOARD_STATS,
    get_cache_metrics,
    tracked_cache_get,
    tracked_cache_set,
)
from .explain import get_sample_index_plans
from .middleware import get_request_metrics
from .models import BenchmarkRun


def dashboard_view(request):
    stats = tracked_cache_get(CACHE_KEY_DASHBOARD_STATS)
    cache_status = "HIT" if stats is not None else "MISS"
    if stats is None:
        stats = compute_dashboard_stats()
        tracked_cache_set(CACHE_KEY_DASHBOARD_STATS, stats, timeout=300)

    recent_benchmarks = BenchmarkRun.objects.all()[:6]
    context = {
        "active_page": "dashboard",
        "stats": stats,
        "cache_status": cache_status,
        "cache_metrics": get_cache_metrics(),
        "request_metrics": get_request_metrics(),
        "recent_benchmarks": recent_benchmarks,
    }
    return render(request, "dashboard.html", context)


def products_view(request):
    search = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()

    qs = (
        Product.objects.select_related("category", "stock")
        .only(
            "id",
            "sku",
            "name",
            "price",
            "is_active",
            "created_at",
            "category__id",
            "category__name",
            "stock__quantity",
            "stock__reorder_level",
            "stock__warehouse_location",
        )
        .order_by("-created_at")
    )

    if search:
        qs = qs.filter(name__icontains=search) | qs.filter(sku__icontains=search)
    if category_id:
        qs = qs.filter(category_id=category_id)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    categories = Category.objects.only("id", "name").order_by("name")

    return render(
        request,
        "products.html",
        {
            "active_page": "products",
            "page_obj": page_obj,
            "categories": categories,
            "search": search,
            "selected_category": category_id,
        },
    )


def categories_view(request):
    categories = get_category_summary_optimized()
    return render(
        request,
        "categories.html",
        {
            "active_page": "categories",
            "categories": categories,
        },
    )


def orders_view(request):
    status_filter = request.GET.get("status", "").strip()
    items_qs = OrderItem.objects.select_related("product").only(
        "id",
        "order_id",
        "quantity",
        "unit_price",
        "product__sku",
        "product__name",
    )
    qs = (
        Order.objects.select_related("customer")
        .defer("notes")
        .prefetch_related(Prefetch("items", queryset=items_qs))
        .order_by("-created_at")
    )
    if status_filter:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "orders.html",
        {
            "active_page": "orders",
            "page_obj": page_obj,
            "selected_status": status_filter,
            "status_choices": Order.STATUS_CHOICES,
        },
    )


def performance_monitoring_view(request):
    benchmarks = BenchmarkRun.objects.all()[:20]
    explain_plans = get_sample_index_plans()
    return render(
        request,
        "performance_monitoring.html",
        {
            "active_page": "performance",
            "benchmarks": benchmarks,
            "explain_plans": explain_plans,
            "cache_metrics": get_cache_metrics(),
            "request_metrics": get_request_metrics(),
        },
    )


def query_optimization_view(request):
    return render(
        request,
        "query_optimization.html",
        {
            "active_page": "optimization",
            "total_products": Product.objects.count(),
            "total_orders": Order.objects.count(),
            "total_customers": Customer.objects.count(),
        },
    )
