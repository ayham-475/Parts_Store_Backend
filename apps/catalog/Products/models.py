from django.conf import settings
from django.db import models


class Product(models.Model):
    class PartCondition(models.TextChoices):
        NEW_ORIGINAL = "new_original", "أصلي جديد"
        NEW_AFTERMARKET = "new_aftermarket", "تجاري / بديل"
        USED = "used", "مستعمل"
        REFURBISHED = "refurbished", "مجدّد"

    class QualityGrade(models.TextChoices):
        GENUINE = "genuine", "أصلي وكالة (Genuine)"
        OEM = "oem", "جودة ممتازة (OEM)"
        PREMIUM_AFTERMARKET = "premium_aftermarket", "تجاري معتمد"
        STANDARD_AFTERMARKET = "standard_aftermarket", "تجاري قياسي"
        ECONOMY = "economy", "اقتصادي"
        UNKNOWN = "unknown", "غير محدد"

    # Relationships
 # Relationships
    master_part = models.ForeignKey(
        "catalog.MasterPart",
        on_delete=models.PROTECT,
        related_name="products",
    )
    part_number = models.ForeignKey(
        "catalog.PartNumber",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="products",
    )
    part_brand = models.ForeignKey(
        "catalog.PartBrand",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )

    # Core fields
    sku = models.CharField(max_length=100, unique=True)
    product_name_ar = models.CharField(max_length=220)
    product_name_en = models.CharField(max_length=220, null=True, blank=True)
    product_description = models.TextField(null=True, blank=True)

    # Condition and quality
    part_condition = models.CharField(
        max_length=25,
        choices=PartCondition.choices,
        default=PartCondition.NEW_ORIGINAL,
    )
    quality_grade = models.CharField(
        max_length=30,
        choices=QualityGrade.choices,
        default=QualityGrade.UNKNOWN,
    )

    # Pricing, origin, and warranty
    price_yer = models.DecimalField(max_digits=14, decimal_places=2)
    compare_at_price_yer = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
    )
    origin_country = models.CharField(max_length=100, null=True, blank=True)
    warranty_days = models.PositiveIntegerField(default=0)

    # Status and timestamps
    is_active = models.BooleanField(default=True)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "products"
        indexes = [
            models.Index(fields=["is_active", "product_name_ar"], name="idx_products_active_name_ar"),
        ]

    def __str__(self):
        return f"{self.sku} - {self.product_name_ar}"


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image_url = models.TextField()
    alt_text = models.CharField(max_length=180, null=True, blank=True)
    sort_order = models.IntegerField(default=0)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "product_images"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"Image #{self.id} - {self.product.sku}"
