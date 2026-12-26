from django.contrib import admin
from .models import Category, InventoryStock, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "created_at")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "sku", "name", "category", "price", "is_active", "created_at")
    list_filter = ("is_active", "category")
    search_fields = ("sku", "name")
    list_select_related = ("category",)


@admin.register(InventoryStock)
class InventoryStockAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "quantity", "reorder_level", "warehouse_location", "last_restocked_at")
    list_filter = ("warehouse_location",)
    search_fields = ("product__sku", "product__name")
    list_select_related = ("product",)
