from django.db import models

# Create your models here.
from django.db import models


class PartCategory(models.Model):
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
    )
    name_ar = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120)
    slug = models.CharField(max_length=140, unique=True)
    description = models.TextField(null=True, blank=True)
    sort_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "part_categories"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.name_ar


class PartBrand(models.Model):
    name_ar = models.CharField(max_length=100, null=True, blank=True)
    name_en = models.CharField(max_length=100, unique=True)
    logo_url = models.TextField(null=True, blank=True)
    country_of_origin = models.CharField(max_length=100, null=True, blank=True)
    website_url = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "part_brands"

    def __str__(self):
        return self.name_en


class MasterPart(models.Model):
    category = models.ForeignKey(
        PartCategory,
        on_delete=models.PROTECT,
        related_name="master_parts",
    )
    name_ar = models.CharField(max_length=180)
    name_en = models.CharField(max_length=180, null=True, blank=True)
    slug = models.CharField(max_length=200, unique=True, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    technical_specs = models.JSONField(default=dict, blank=True)
    is_universal = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "master_parts"
        indexes = [
            models.Index(fields=["name_ar"], name="idx_master_parts_name_ar"),
            models.Index(fields=["name_en"], name="idx_master_parts_name_en"),
        ]

    def __str__(self):
        return self.name_ar


class PartNumber(models.Model):
    class NumberType(models.TextChoices):
        OEM = "oem", "أصلي (OEM)"
        MANUFACTURER = "manufacturer", "الشركة المصنعة"
        AFTERMARKET = "aftermarket", "تجاري / بديل"
        CROSS_REFERENCE = "cross_reference", "رقم مرجعي بديل"
        INTERNAL = "internal", "رقم داخلي"

    master_part = models.ForeignKey(
        MasterPart,
        on_delete=models.CASCADE,
        related_name="part_numbers",
    )
    part_brand = models.ForeignKey(
        PartBrand,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="part_numbers",
    )
    part_number = models.CharField(max_length=120)
    normalized_number = models.CharField(max_length=120, db_index=True)
    number_type = models.CharField(max_length=25, choices=NumberType.choices)
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "part_numbers"
        unique_together = ("master_part", "normalized_number")

    def __str__(self):
        return f"{self.part_number} ({self.number_type})"


class PartCompatibility(models.Model):
    master_part = models.ForeignKey(
        MasterPart,
        on_delete=models.CASCADE,
        related_name="compatibilities",
    )
    generation = models.ForeignKey(
        "vehicles.VehicleGeneration",
        on_delete=models.PROTECT,
        related_name="part_compatibilities",
    )
    engine = models.ForeignKey(
        "vehicles.VehicleEngine",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="part_compatibilities",
    )
    year_from = models.SmallIntegerField()
    year_to = models.SmallIntegerField()
    fitment_notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "part_compatibilities"
        unique_together = ("master_part", "generation", "engine", "year_from", "year_to")
        indexes = [
            models.Index(
                fields=["master_part", "generation", "engine"],
                name="idx_compat_part_vehicle",
            ),
            models.Index(
                fields=["generation", "engine"],
                name="idx_compat_generation",
            ),
        ]

    def __str__(self):
        return f"{self.master_part} -> {self.generation} ({self.year_from}-{self.year_to})"