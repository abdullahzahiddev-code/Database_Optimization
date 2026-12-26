"""Root URL configuration for Smart Inventory Management System."""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Frontend Dashboard & Pages
    path("", include("performance.urls")),
    # REST API endpoints
    path("api/", include("inventory.api_urls")),
    path("api/", include("orders.api_urls")),
    path("api/", include("performance.api_urls")),
]

if settings.DEBUG and "debug_toolbar" in settings.INSTALLED_APPS:
    import debug_toolbar

    urlpatterns = [
        path("__debug__/", include(debug_toolbar.urls)),
    ] + urlpatterns
