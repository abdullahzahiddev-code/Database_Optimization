from django.urls import path
from .api_views import (
    BenchmarkHistoryAPIView,
    CachedSummaryAPIView,
    DashboardStatsAPIView,
    OptimizedQueryAPIView,
    RunBenchmarkAPIView,
    SlowQueryAPIView,
)

urlpatterns = [
    path("dashboard/stats/", DashboardStatsAPIView.as_view(), name="api-dashboard-stats"),
    path("performance/slow-query/", SlowQueryAPIView.as_view(), name="api-slow-query"),
    path("performance/optimized-query/", OptimizedQueryAPIView.as_view(), name="api-optimized-query"),
    path("performance/cached-summary/", CachedSummaryAPIView.as_view(), name="api-cached-summary"),
    path("performance/run-benchmark/", RunBenchmarkAPIView.as_view(), name="api-run-benchmark"),
    path("performance/benchmarks/", BenchmarkHistoryAPIView.as_view(), name="api-benchmark-history"),
]
