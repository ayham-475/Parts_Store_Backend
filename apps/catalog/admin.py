from django.contrib import admin
from .models import (
    PartCategory,
    PartBrand,
    MasterPart,
    PartNumber,
    PartCompatibility,

)

admin.site.register(PartCategory)
admin.site.register(PartBrand)
admin.site.register(MasterPart)
admin.site.register(PartNumber)
admin.site.register(PartCompatibility)
