"""Real database and cache benchmarking utilities using CaptureQueriesContext."""
import time
from django.db import connection
from django.test.utils import CaptureQueriesContext
from inventory.queries import (
    get_category_summary_optimized,
    get_category_summary_unoptimized,
    get_products_optimized,
    get_products_unoptimized,
)
from orders.queries import get_orders_optimized, get_orders_unoptimized
from .cache_utils import tracked_cache_delete, tracked_cache_get, tracked_cache_set
from .models import BenchmarkRun


def measure_callable(func, *args, **kwargs) -> dict:
    """Execute a callable and measure actual SQL query count and wall-clock time."""
    with CaptureQueriesContext(connection) as ctx:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 3)

    return {
        "query_count": len(ctx.captured_queries),
        "execution_time_ms": elapsed_ms,
        "row_count": len(result) if isinstance(result, (list, tuple)) else 1,
        "result": result,
    }


def benchmark_products_query(limit: int = 100, save: bool = False) -> dict:
    unopt = measure_callable(get_products_unoptimized, limit=limit)
    opt = measure_callable(get_products_optimized, limit=limit)

    record = None
    if save:
        record = BenchmarkRun.objects.create(
            name=f"Products List ({limit} rows): N+1 vs select_related+only",
            category=BenchmarkRun.CATEGORY_QUERY,
            unoptimized_queries=unopt["query_count"],
            optimized_queries=opt["query_count"],
            unoptimized_time_ms=unopt["execution_time_ms"],
            optimized_time_ms=opt["execution_time_ms"],
            notes="Compares naive ForeignKey/OneToOne traversal against select_related('category', 'stock') + only().",
        )

    return {
        "name": f"Products List ({limit} rows)",
        "unoptimized_queries": unopt["query_count"],
        "optimized_queries": opt["query_count"],
        "unoptimized_time_ms": unopt["execution_time_ms"],
        "optimized_time_ms": opt["execution_time_ms"],
        "record_id": record.id if record else None,
    }


def benchmark_orders_query(limit: int = 50, save: bool = False) -> dict:
    unopt = measure_callable(get_orders_unoptimized, limit=limit)
    opt = measure_callable(get_orders_optimized, limit=limit)

    record = None
    if save:
        record = BenchmarkRun.objects.create(
            name=f"Orders + Items ({limit} orders): N+1 vs prefetch_related",
            category=BenchmarkRun.CATEGORY_QUERY,
            unoptimized_queries=unopt["query_count"],
            optimized_queries=opt["query_count"],
            unoptimized_time_ms=unopt["execution_time_ms"],
            optimized_time_ms=opt["execution_time_ms"],
            notes="Compares nested order->items->product loops against select_related + Prefetch.",
        )

    return {
        "name": f"Orders + Items ({limit} orders)",
        "unoptimized_queries": unopt["query_count"],
        "optimized_queries": opt["query_count"],
        "unoptimized_time_ms": unopt["execution_time_ms"],
        "optimized_time_ms": opt["execution_time_ms"],
        "record_id": record.id if record else None,
    }


def benchmark_category_aggregation(save: bool = False) -> dict:
    unopt = measure_callable(get_category_summary_unoptimized)
    opt = measure_callable(get_category_summary_optimized)

    record = None
    if save:
        record = BenchmarkRun.objects.create(
            name="Category Aggregation: Python loop vs SQL annotate()",
            category=BenchmarkRun.CATEGORY_QUERY,
            unoptimized_queries=unopt["query_count"],
            optimized_queries=opt["query_count"],
            unoptimized_time_ms=unopt["execution_time_ms"],
            optimized_time_ms=opt["execution_time_ms"],
            notes="Compares per-category product queries against single SQL GROUP BY annotate().",
        )

    return {
        "name": "Category Aggregation",
        "unoptimized_queries": unopt["query_count"],
        "optimized_queries": opt["query_count"],
        "unoptimized_time_ms": unopt["execution_time_ms"],
        "optimized_time_ms": opt["execution_time_ms"],
        "record_id": record.id if record else None,
    }


def benchmark_cache_performance(save: bool = False) -> dict:
    """Measure uncached DB aggregation vs cached retrieval."""
    bench_key = "perf:benchmark:category_summary"
    tracked_cache_delete(bench_key)

    def uncached_fetch():
        data = get_category_summary_optimized()
        tracked_cache_set(bench_key, data, timeout=120)
        return data

    def cached_fetch():
        return tracked_cache_get(bench_key)

    uncached = measure_callable(uncached_fetch)
    cached = measure_callable(cached_fetch)

    record = None
    if save:
        record = BenchmarkRun.objects.create(
            name="Category Summary: Uncached DB vs Cached",
            category=BenchmarkRun.CATEGORY_CACHE,
            unoptimized_queries=uncached["query_count"],
            optimized_queries=cached["query_count"],
            unoptimized_time_ms=uncached["execution_time_ms"],
            optimized_time_ms=cached["execution_time_ms"],
            uncached_time_ms=uncached["execution_time_ms"],
            cached_time_ms=cached["execution_time_ms"],
            notes="Measures cold DB query + cache write vs warm cache hit.",
        )

    return {
        "name": "Uncached vs Cached Summary",
        "uncached_queries": uncached["query_count"],
        "cached_queries": cached["query_count"],
        "uncached_time_ms": uncached["execution_time_ms"],
        "cached_time_ms": cached["execution_time_ms"],
        "record_id": record.id if record else None,
    }


def run_all_benchmarks(save: bool = True) -> dict:
    """Run all database and cache benchmarks and return measured results."""
    return {
        "products": benchmark_products_query(limit=100, save=save),
        "orders": benchmark_orders_query(limit=50, save=save),
        "categories": benchmark_category_aggregation(save=save),
        "caching": benchmark_cache_performance(save=save),
    }
