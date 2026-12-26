from rest_framework import serializers
from .models import Category, InventoryStock, Product


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True, default=0)
    avg_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True, required=False)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description", "product_count", "avg_price", "created_at"]


class InventoryStockSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = InventoryStock
        fields = ["quantity", "reorder_level", "warehouse_location", "is_low_stock", "last_restocked_at"]


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    stock = InventoryStockSerializer(read_only=True)
    initial_stock = serializers.IntegerField(write_only=True, required=False, min_value=0, default=0)
    warehouse_location = serializers.CharField(write_only=True, required=False, default="WH-MAIN")

    class Meta:
        model = Product
        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "sku",
            "description",
            "price",
            "cost_price",
            "is_active",
            "stock",
            "initial_stock",
            "warehouse_location",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Price must be non-negative.")
        return value

    def validate_cost_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Cost price must be non-negative.")
        return value

    def create(self, validated_data):
        initial_stock = validated_data.pop("initial_stock", 0)
        warehouse_location = validated_data.pop("warehouse_location", "WH-MAIN")
        product = Product.objects.create(**validated_data)
        InventoryStock.objects.create(
            product=product,
            quantity=initial_stock,
            warehouse_location=warehouse_location,
        )
        return product

    def update(self, instance, validated_data):
        initial_stock = validated_data.pop("initial_stock", None)
        warehouse_location = validated_data.pop("warehouse_location", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()

        if initial_stock is not None or warehouse_location is not None:
            stock, _ = InventoryStock.objects.get_or_create(product=instance)
            if initial_stock is not None:
                stock.quantity = initial_stock
            if warehouse_location is not None:
                stock.warehouse_location = warehouse_location
            stock.save()
        return instance
