from django.contrib import admin
from .models import BenchmarkRun


@admin.register(BenchmarkRun)
class BenchmarkRunAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
        "unoptimized_queries",
        "optimized_queries",
        "unoptimized_time_ms",
        "optimized_time_ms",
        "created_at",
    )
    list_filter = ("category",)
