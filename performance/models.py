from django.db import models


class BenchmarkRun(models.Model):
    """Stores actual measured database and cache benchmark results."""

    CATEGORY_QUERY = "query_optimization"
    CATEGORY_CACHE = "caching"
    CATEGORY_INDEX = "indexing"

    name = models.CharField(max_length=120)
    category = models.CharField(max_length=40, default=CATEGORY_QUERY)
    unoptimized_queries = models.IntegerField(default=0)
    optimized_queries = models.IntegerField(default=0)
    unoptimized_time_ms = models.FloatField(default=0.0)
    optimized_time_ms = models.FloatField(default=0.0)
    uncached_time_ms = models.FloatField(null=True, blank=True)
    cached_time_ms = models.FloatField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "-created_at"], name="idx_bench_cat_created"),
        ]

    @property
    def query_reduction_pct(self) -> float:
        if self.unoptimized_queries <= 0:
            return 0.0
        return round(
            ((self.unoptimized_queries - self.optimized_queries) / self.unoptimized_queries) * 100,
            2,
        )

    @property
    def speedup_factor(self) -> float:
        if self.optimized_time_ms <= 0:
            return 0.0
        return round(self.unoptimized_time_ms / self.optimized_time_ms, 2)

    def __str__(self) -> str:
        return f"{self.name} ({self.created_at:%Y-%m-%d %H:%M})"
