from django.conf import settings
from django.db import models
from app.products.models import Product
class Inventory(models.Model):

    product = models.OneToOneField(
        Product,
        on_delete=models.PROTECT,
        related_name="inventory",
    )
    quantity_on_hand = models.PositiveIntegerField(default=0)
    quantity_reserved = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        db_table = "inventory"
        indexes = [
            models.Index(
                    fields=["quantity_on_hand", "low_stock_threshold"],
                    name="idx_inventory_low_stock",
                ),
                 ]

        def __str__(self):
             return f"Inventory - {self.product.sku} ({self.quantity_on_hand})"


class InventoryMovement(models.Model):
    class MovementType(models.TextChoices):
        PURCHASE_RECEIPT = "purchase_receipt", "توريد / شراء"
        SALE_DISPATCH = "sale_dispatch", "صرف بيع"
        RESERVATION = "reservation", "حجز"
        RESERVATION_RELEASE = "reservation_release", "إلغاء حجز"
        CUSTOMER_RETURN = "customer_return", "مرتجع عميل"
        STOCK_ADJUSTMENT = "stock_adjustment", "تعديل جردي"
        DAMAGE_WRITEOFF = "damage_writeoff", "تالف"

    inventory = models.ForeignKey(
        Inventory,
        on_delete=models.PROTECT,
        related_name="movements",
    )
    performed_by_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_movements",
    )
    movement_type = models.CharField(
        max_length=30,
        choices=MovementType.choices,
    )
    quantity_delta = models.IntegerField(default=0)
    reserved_delta = models.IntegerField(default=0)
    quantity_on_hand_after = models.PositiveIntegerField()
    quantity_reserved_after = models.PositiveIntegerField()
    reference_type = models.CharField(max_length=40, null=True, blank=True)
    reference_id = models.BigIntegerField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "inventory_movements"
        indexes = [
            models.Index(
                fields=["inventory", "created_at"],
                name="idx_inv_movements_inv_time",
            ),
            models.Index(
                fields=["reference_type", "reference_id"],
                name="idx_inv_movements_ref",
            ),
        ]

    def __str__(self):
        return f"{self.movement_type} ({self.quantity_delta}) - {self.inventory.product.sku}";