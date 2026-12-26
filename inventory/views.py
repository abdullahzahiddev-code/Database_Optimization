from django.conf import settings
from django.db.models import Avg, Count
from rest_framework import status, viewsets
from rest_framework.response import Response
from performance.cache_utils import (
    CACHE_KEY_CATEGORIES,
    CACHE_KEY_PRODUCTS_LIST_PREFIX,
    get_namespace_version,
    tracked_cache_get,
    tracked_cache_set,
)
from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


class CategoryViewSet(viewsets.ModelViewSet):
    """
    Category API with database-level annotation and low-level caching.
    Cache is automatically invalidated via signals when categories or products change.
    """

    serializer_class = CategorySerializer
    search_fields = ["name", "slug"]
    ordering_fields = ["name", "created_at"]

    def get_queryset(self):
        return (
            Category.objects.annotate(
                product_count=Count("products"),
                avg_price=Avg("products__price"),
            )
            .order_by("name")
        )

    def list(self, request, *args, **kwargs):
        # Use low-level cache for unfiltered category list
        if not request.query_params:
            cached = tracked_cache_get(CACHE_KEY_CATEGORIES)
            if cached is not None:
                return Response(cached)

        response = super().list(request, *args, **kwargs)
        if not request.query_params and response.status_code == status.HTTP_200_OK:
            tracked_cache_set(CACHE_KEY_CATEGORIES, response.data, timeout=settings.CACHE_TTL)
        return response


class ProductViewSet(viewsets.ModelViewSet):
    """
    Optimized Product CRUD ViewSet:
    - Uses select_related('category', 'stock') to avoid N+1 queries
    - Uses paginated responses
    - Caches list responses by namespace version + query string
    """

    serializer_class = ProductSerializer
    filterset_fields = ["category", "is_active"]
    search_fields = ["name", "sku"]
    ordering_fields = ["price", "created_at", "name"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return Product.objects.select_related("category", "stock").all()

    def list(self, request, *args, **kwargs):
        use_cache = request.query_params.get("nocache") != "1"
        version = get_namespace_version(f"{CACHE_KEY_PRODUCTS_LIST_PREFIX}:version")
        cache_key = f"{CACHE_KEY_PRODUCTS_LIST_PREFIX}:v{version}:{request.META.get('QUERY_STRING', '')}"

        if use_cache:
            cached = tracked_cache_get(cache_key)
            if cached is not None:
                resp = Response(cached)
                resp["X-Cache-Status"] = "HIT"
                return resp

        response = super().list(request, *args, **kwargs)
        if use_cache and response.status_code == status.HTTP_200_OK:
            tracked_cache_set(cache_key, response.data, timeout=settings.CACHE_TTL)
        response["X-Cache-Status"] = "MISS"
        return response
