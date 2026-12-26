from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("products/", views.products_view, name="products"),
    path("categories/", views.categories_view, name="categories"),
    path("orders/", views.orders_view, name="orders"),
    path("performance/", views.performance_monitoring_view, name="performance-monitoring"),
    path("optimization/", views.query_optimization_view, name="query-optimization"),
]
