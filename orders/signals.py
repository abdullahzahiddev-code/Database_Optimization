from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from performance.cache_utils import invalidate_order_caches
from .models import Order, OrderItem


@receiver([post_save, post_delete], sender=Order)
def on_order_change(sender, **kwargs):
    invalidate_order_caches()


@receiver([post_save, post_delete], sender=OrderItem)
def on_order_item_change(sender, **kwargs):
    invalidate_order_caches()
