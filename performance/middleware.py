"""Middleware to measure request response time and SQL query count."""
import threading
import time
from django.db import connection

_perf_lock = threading.Lock()
_request_stats = {
    "total_requests": 0,
    "total_time_ms": 0.0,
    "total_queries": 0,
    "last_query_count": 0,
    "last_response_time_ms": 0.0,
}


def get_request_metrics() -> dict:
    """Return measured request performance averages."""
    with _perf_lock:
        total = _request_stats["total_requests"]
        avg_time = round(_request_stats["total_time_ms"] / total, 2) if total > 0 else 0.0
        avg_queries = round(_request_stats["total_queries"] / total, 2) if total > 0 else 0.0
        return {
            "total_requests": total,
            "avg_response_time_ms": avg_time,
            "avg_query_count": avg_queries,
            "last_query_count": _request_stats["last_query_count"],
            "last_response_time_ms": _request_stats["last_response_time_ms"],
        }


class QueryPerformanceMiddleware:
    """Records per-request SQL query count and latency into response headers."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_queries = len(connection.queries)
        start_time = time.perf_counter()

        response = self.get_response(request)

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        query_count = max(0, len(connection.queries) - start_queries)

        response["X-Query-Count"] = str(query_count)
        response["X-Response-Time-Ms"] = str(elapsed_ms)

        # Skip static and debug toolbar assets from rolling stats
        if not request.path.startswith(("/static/", "/__debug__/")):
            with _perf_lock:
                _request_stats["total_requests"] += 1
                _request_stats["total_time_ms"] += elapsed_ms
                _request_stats["total_queries"] += query_count
                _request_stats["last_query_count"] = query_count
                _request_stats["last_response_time_ms"] = elapsed_ms

        return response
