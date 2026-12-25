from django.db import models

# Create your models here.
from django.db import models


class VehicleBrand(models.Model):
    name_ar = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100, unique=True)
    slug = models.CharField(max_length=120, unique=True)
    logo_url = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "vehicle_brands"

    def __str__(self):
        return self.name_ar


class VehicleModel(models.Model):
    brand = models.ForeignKey(
        VehicleBrand,
        on_delete=models.PROTECT,
        related_name="models",
    )
    name_ar = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100)
    model_code = models.CharField(max_length=60, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "vehicle_models"
        unique_together = ("brand", "name_en")

    def __str__(self):
        return f"{self.brand.name_en} {self.name_en}"


class VehicleGeneration(models.Model):
    model = models.ForeignKey(
        VehicleModel,
        on_delete=models.PROTECT,
        related_name="generations",
    )
    generation_name = models.CharField(max_length=100)
    generation_code = models.CharField(max_length=60, null=True, blank=True)
    year_from = models.SmallIntegerField(null=True, blank=True)
    year_to = models.SmallIntegerField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "vehicle_generations"
        unique_together = ("model", "generation_code")

    def __str__(self):
        return f"{self.model} - {self.generation_name}"


class VehicleEngine(models.Model):
    class FuelType(models.TextChoices):
        PETROL = "petrol", "بنزين"
        DIESEL = "diesel", "ديزل"
        HYBRID = "hybrid", "هايبرد"
        ELECTRIC = "electric", "كهربائي"
        LPG = "lpg", "غاز"
        OTHER = "other", "أخرى"

    generation = models.ForeignKey(
        VehicleGeneration,
        on_delete=models.PROTECT,
        related_name="engines",
    )
    engine_code = models.CharField(max_length=60)
    engine_name = models.CharField(max_length=120, null=True, blank=True)
    displacement_cc = models.PositiveIntegerField(null=True, blank=True)
    fuel_type = models.CharField(
        max_length=20,
        choices=FuelType.choices,
        default=FuelType.PETROL,
    )
    year_from = models.SmallIntegerField(null=True, blank=True)
    year_to = models.SmallIntegerField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "vehicle_engines"
        unique_together = ("generation", "engine_code")

    def __str__(self):
        return f"{self.generation} ({self.engine_code})"