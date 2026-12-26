"""Low-level caching utilities, hit/miss tracking, and cache invalidation helpers."""
import threading
from django.core.cache import cache

CACHE_KEY_CATEGORIES = "inv:categories:list"
CACHE_KEY_DASHBOARD_STATS = "inv:dashboard:stats"
CACHE_KEY_INVENTORY_SUMMARY = "inv:inventory:summary"
CACHE_KEY_PRODUCTS_LIST_PREFIX = "inv:products:list"
CACHE_KEY_ORDERS_LIST_PREFIX = "ord:orders:list"

_metrics_lock = threading.Lock()
_cache_metrics = {
    "hits": 0,
    "misses": 0,
    "sets": 0,
    "invalidations": 0,
}


def tracked_cache_get(key: str, default=None):
    """Retrieve a value from cache while recording hit/miss metrics."""
    value = cache.get(key)
    with _metrics_lock:
        if value is not None:
            _cache_metrics["hits"] += 1
        else:
            _cache_metrics["misses"] += 1
    return default if value is None else value


def tracked_cache_set(key: str, value, timeout: int = 300):
    """Store a value in cache and increment the set counter."""
    cache.set(key, value, timeout=timeout)
    with _metrics_lock:
        _cache_metrics["sets"] += 1


def tracked_cache_delete(key: str):
    """Delete a cache key and increment the invalidation counter."""
    cache.delete(key)
    with _metrics_lock:
        _cache_metrics["invalidations"] += 1


def get_cache_metrics() -> dict:
    """Return a snapshot of cache hit/miss/set/invalidation statistics."""
    with _metrics_lock:
        hits = _cache_metrics["hits"]
        misses = _cache_metrics["misses"]
        total = hits + misses
        hit_rate = round((hits / total) * 100, 2) if total > 0 else 0.0
        return {
            "hits": hits,
            "misses": misses,
            "sets": _cache_metrics["sets"],
            "invalidations": _cache_metrics["invalidations"],
            "total_lookups": total,
            "hit_rate_pct": hit_rate,
        }


def reset_cache_metrics():
    """Reset in-memory cache hit/miss counters (useful for tests/benchmarks)."""
    with _metrics_lock:
        _cache_metrics["hits"] = 0
        _cache_metrics["misses"] = 0
        _cache_metrics["sets"] = 0
        _cache_metrics["invalidations"] = 0


def _bump_version(version_key: str) -> int:
    """Bump a cache namespace version key to invalidate paginated keys cleanly."""
    current = cache.get(version_key)
    new_version = (current or 1) + 1
    cache.set(version_key, new_version, timeout=None)
    return new_version


def get_namespace_version(version_key: str) -> int:
    version = cache.get(version_key)
    if version is None:
        version = 1
        cache.set(version_key, version, timeout=None)
    return version


def invalidate_product_caches():
    """Invalidate product lists, inventory summaries, and dashboard stats."""
    tracked_cache_delete(CACHE_KEY_DASHBOARD_STATS)
    tracked_cache_delete(CACHE_KEY_INVENTORY_SUMMARY)
    _bump_version(f"{CACHE_KEY_PRODUCTS_LIST_PREFIX}:version")


def invalidate_category_caches():
    """Invalidate category lists and dependent product/dashboard caches."""
    tracked_cache_delete(CACHE_KEY_CATEGORIES)
    invalidate_product_caches()


def invalidate_order_caches():
    """Invalidate order lists and dashboard stats."""
    tracked_cache_delete(CACHE_KEY_DASHBOARD_STATS)
    _bump_version(f"{CACHE_KEY_ORDERS_LIST_PREFIX}:version")


def invalidate_all_caches():
    """Clear all inventory, category, order, and dashboard caches."""
    invalidate_category_caches()
    invalidate_order_caches()
