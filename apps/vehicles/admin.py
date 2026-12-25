from django.contrib import admin
from .models import VehicleBrand, VehicleModel, VehicleGeneration, VehicleEngine

admin.site.register(VehicleBrand)
admin.site.register(VehicleModel)
admin.site.register(VehicleGeneration)
admin.site.register(VehicleEngine)