from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from performance.cache_utils import invalidate_category_caches, invalidate_product_caches
from .models import Category, InventoryStock, Product


@receiver([post_save, post_delete], sender=Product)
def on_product_change(sender, **kwargs):
    invalidate_product_caches()


@receiver([post_save, post_delete], sender=InventoryStock)
def on_stock_change(sender, **kwargs):
    invalidate_product_caches()


@receiver([post_save, post_delete], sender=Category)
def on_category_change(sender, **kwargs):
    invalidate_category_caches()
