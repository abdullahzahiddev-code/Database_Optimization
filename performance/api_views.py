"""REST API views for dashboard stats and performance benchmarking."""
from django.conf import settings
from django.db.models import F, Sum
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from customers.models import Customer
from inventory.models import Category, InventoryStock, Product
from inventory.queries import (
    get_category_summary_optimized,
    get_products_optimized,
    get_products_unoptimized,
)
from orders.models import Order
from orders.queries import get_order_status_breakdown
from .benchmarks import measure_callable, run_all_benchmarks
from .cache_utils import (
    CACHE_KEY_DASHBOARD_STATS,
    get_cache_metrics,
    tracked_cache_get,
    tracked_cache_set,
)
from .explain import get_sample_index_plans
from .middleware import get_request_metrics
from .models import BenchmarkRun


def compute_dashboard_stats() -> dict:
    """Compute aggregate dashboard statistics using optimized ORM queries."""
    stock_agg = InventoryStock.objects.aggregate(
        total_units=Sum("quantity"),
    )
    low_stock_count = InventoryStock.objects.filter(quantity__lte=F("reorder_level")).count()

    return {
        "total_products": Product.objects.count(),
        "total_orders": Order.objects.count(),
        "total_customers": Customer.objects.count(),
        "total_categories": Category.objects.count(),
        "total_inventory_units": stock_agg["total_units"] or 0,
        "low_stock_count": low_stock_count,
        "order_status_breakdown": get_order_status_breakdown(),
        "category_summary": get_category_summary_optimized(),
    }


class DashboardStatsAPIView(APIView):
    """GET /api/dashboard/stats/ - Cached dashboard statistics + live metrics."""

    def get(self, request):
        nocache = request.query_params.get("nocache") == "1"
        cache_status = "MISS"
        stats = None

        if not nocache:
            stats = tracked_cache_get(CACHE_KEY_DASHBOARD_STATS)
            if stats is not None:
                cache_status = "HIT"

        if stats is None:
            stats = compute_dashboard_stats()
            if not nocache:
                tracked_cache_set(CACHE_KEY_DASHBOARD_STATS, stats, timeout=settings.CACHE_TTL)

        payload = {
            **stats,
            "cache_status": cache_status,
            "cache_metrics": get_cache_metrics(),
            "request_metrics": get_request_metrics(),
        }
        response = Response(payload, status=status.HTTP_200_OK)
        response["X-Cache-Status"] = cache_status
        return response


class SlowQueryAPIView(APIView):
    """GET /api/performance/slow-query/ - Demonstrates unoptimized N+1 query."""

    def get(self, request):
        limit = min(int(request.query_params.get("limit", 100)), 500)
        measured = measure_callable(get_products_unoptimized, limit=limit)
        return Response(
            {
                "mode": "unoptimized",
                "technique": "Naive ORM query without select_related/only (N+1 problem)",
                "query_count": measured["query_count"],
                "execution_time_ms": measured["execution_time_ms"],
                "row_count": measured["row_count"],
                "sample": measured["result"][:10],
            },
            status=status.HTTP_200_OK,
        )


class OptimizedQueryAPIView(APIView):
    """GET /api/performance/optimized-query/ - Demonstrates select_related + only()."""

    def get(self, request):
        limit = min(int(request.query_params.get("limit", 100)), 500)
        measured = measure_callable(get_products_optimized, limit=limit)
        return Response(
            {
                "mode": "optimized",
                "technique": "select_related('category', 'stock') + only()",
                "query_count": measured["query_count"],
                "execution_time_ms": measured["execution_time_ms"],
                "row_count": measured["row_count"],
                "sample": measured["result"][:10],
            },
            status=status.HTTP_200_OK,
        )


class CachedSummaryAPIView(APIView):
    """GET /api/performance/cached-summary/ - Demonstrates @cache_page decorator."""

    @method_decorator(cache_page(60 * 5))
    def get(self, request):
        measured = measure_callable(get_category_summary_optimized)
        return Response(
            {
                "mode": "cache_page(300)",
                "query_count": measured["query_count"],
                "execution_time_ms": measured["execution_time_ms"],
                "categories": measured["result"],
            },
            status=status.HTTP_200_OK,
        )


class RunBenchmarkAPIView(APIView):
    """POST /api/performance/run-benchmark/ - Runs real benchmarks & persists results."""

    def post(self, request):
        results = run_all_benchmarks(save=True)
        return Response(
            {
                "status": "completed",
                "results": results,
                "cache_metrics": get_cache_metrics(),
            },
            status=status.HTTP_200_OK,
        )


class BenchmarkHistoryAPIView(APIView):
    """GET /api/performance/benchmarks/ - Lists recorded benchmarks and EXPLAIN plans."""

    def get(self, request):
        runs = list(
            BenchmarkRun.objects.values(
                "id",
                "name",
                "category",
                "unoptimized_queries",
                "optimized_queries",
                "unoptimized_time_ms",
                "optimized_time_ms",
                "uncached_time_ms",
                "cached_time_ms",
                "created_at",
            )[:20]
        )
        return Response(
            {
                "benchmarks": runs,
                "explain_plans": get_sample_index_plans(),
                "cache_metrics": get_cache_metrics(),
                "request_metrics": get_request_metrics(),
            },
            status=status.HTTP_200_OK,
        )
