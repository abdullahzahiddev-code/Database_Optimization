"""Management command to run real database & cache benchmarks from CLI."""
from django.core.management.base import BaseCommand
from performance.benchmarks import run_all_benchmarks


class Command(BaseCommand):
    help = "Run database query, caching, and aggregation benchmarks and save results."

    def handle(self, *args, **options):
        results = run_all_benchmarks(save=True)
        self.stdout.write(self.style.SUCCESS("=== Measured Benchmark Results ==="))
        for key, data in results.items():
            self.stdout.write(f"[{key}] {data}")
