from decimal import Decimal
from pathlib import Path

from rest_framework import serializers

from apps.inventory.serializers import (
    InventoryInputSerializer,
    InventoryMovementInputSerializer,
)
from apps.vehicles.models import VehicleEngine, VehicleGeneration

from .models import (
    MasterPart,
    PartBrand,
    PartCategory,
    PartNumber,
    Product,
)
from .selectors import is_sku_taken

# ثوابت التحقق من الصور مطابقة لقواعد الفرونت إند (منع رفع ملفات خطرة أو ضخمة)
MAX_PRODUCT_IMAGES = 8
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5MB
ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


# ============================================================
# 1) فاحصات جدول master_parts (وضع موجود مسبقاً / وضع جديد)
# ============================================================

class ExistingMasterPartInputSerializer(serializers.Serializer):
    # PrimaryKeyRelatedField يفحص وجود المعرّف في DB ويرجّع كائن MasterPart جاهزاً داخل "master_part"
    id = serializers.PrimaryKeyRelatedField(
        queryset=MasterPart.objects.filter(is_active=True),
        source="master_part",
        error_messages={"does_not_exist": "القطعة المرجعية المحددة غير موجودة أو غير نشطة."},
    )


class NewMasterPartInputSerializer(serializers.Serializer):
    # source="category" يعني: استقبل "category_id" من الفرونت إند، وخزّنه ككائن category جاهز
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=PartCategory.objects.filter(is_active=True),
        source="category",
        error_messages={"does_not_exist": "الفئة المختارة غير موجودة."},
    )
    name_ar = serializers.CharField(max_length=180, trim_whitespace=True)
    name_en = serializers.CharField(max_length=180, required=False, allow_null=True, allow_blank=True)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    technical_specs = serializers.JSONField(required=False, default=dict)
    is_universal = serializers.BooleanField(default=False)

    def validate_technical_specs(self, value):
        # يحمي الموديل لو أرسل الفرونت إند قائمة [] أو None، لأن حقل القاعدة يتوقع JSON dict
        if value in (None, []):
            return {}
        if not isinstance(value, (dict, list)):
            raise serializers.ValidationError("صيغة المواصفات الفنية غير صحيحة.")
        return value


# ============================================================
# 2) فاحصات جدول part_numbers (وضع موجود مسبقاً / وضع جديد)
# ============================================================

class ExistingPartNumberInputSerializer(serializers.Serializer):
    id = serializers.PrimaryKeyRelatedField(
        queryset=PartNumber.objects.all(),
        source="part_number",
        error_messages={"does_not_exist": "رقم القطعة المحدد غير موجود."},
    )


class NewPartNumberInputSerializer(serializers.Serializer):
    part_brand_id = serializers.PrimaryKeyRelatedField(
        queryset=PartBrand.objects.filter(is_active=True),
        source="part_brand",
        required=False,
        allow_null=True,
    )
    part_number = serializers.CharField(max_length=120, trim_whitespace=True)
    number_type = serializers.ChoiceField(choices=PartNumber.NumberType.choices)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def validate_part_number(self, value: str) -> str:
        # منع إدخال رموز فقط مثل "---" ستصبح فارغة بعد التنظيف في services.py
        if not any(ch.isalnum() for ch in value):
            raise serializers.ValidationError("يجب أن يحتوي رقم القطعة على حروف أو أرقام صالحة.")
        return value


# ============================================================
# 3) فاحص جدول part_compatibilities
# ============================================================

class PartCompatibilityInputSerializer(serializers.Serializer):
    generation_id = serializers.PrimaryKeyRelatedField(
        queryset=VehicleGeneration.objects.all(),
        source="generation",
    )
    engine_id = serializers.PrimaryKeyRelatedField(
        queryset=VehicleEngine.objects.all(),
        source="engine",
        required=False,
        allow_null=True,
    )
    year_from = serializers.IntegerField(min_value=1950, max_value=2100)
    year_to = serializers.IntegerField(min_value=1950, max_value=2100)
    fitment_notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def validate(self, attrs):
        # قاعدة عمل: سنة البداية لا يمكن أن تتجاوز سنة النهاية
        if attrs["year_from"] > attrs["year_to"]:
            raise serializers.ValidationError("سنة البداية يجب أن تكون أقل من أو تساوي سنة النهاية.")

        # قاعدة عمل: إذا تم تحديد محرك، تأكد أنه يتبع فعلاً للجيل المختار
        engine = attrs.get("engine")
        generation = attrs["generation"]
        if engine and engine.generation_id != generation.id:
            raise serializers.ValidationError("المحرك المختار لا يتبع الجيل المحدد.")
        return attrs


# ============================================================
# 4) فاحص بيانات وصف الصور (product_images)
# ============================================================

class ProductImageMetaInputSerializer(serializers.Serializer):
    alt_text = serializers.CharField(max_length=180, required=False, allow_null=True, allow_blank=True)
    is_primary = serializers.BooleanField(default=False)
    sort_order = serializers.IntegerField(min_value=0, default=0)


# ============================================================
# 5) فاحص جدول products (يتجاهل channels بأمان حتى يُضاف للقاعدة)
# ============================================================

class ProductInputSerializer(serializers.Serializer):
    part_brand_id = serializers.PrimaryKeyRelatedField(
        queryset=PartBrand.objects.filter(is_active=True),
        source="part_brand",
        required=False,
        allow_null=True,
    )
    sku = serializers.CharField(max_length=100, trim_whitespace=True)
    product_name_ar = serializers.CharField(max_length=220, trim_whitespace=True)
    product_name_en = serializers.CharField(max_length=220, required=False, allow_null=True, allow_blank=True)
    product_description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    part_condition = serializers.ChoiceField(
        choices=Product.PartCondition.choices,
        default=Product.PartCondition.NEW_ORIGINAL,
    )
    quality_grade = serializers.ChoiceField(
        choices=Product.QualityGrade.choices,
        default=Product.QualityGrade.UNKNOWN,
    )
    price_yer = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    compare_at_price_yer = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal("0.01"),
        required=False,
        allow_null=True,
    )
    origin_country = serializers.CharField(max_length=100, required=False, allow_null=True, allow_blank=True)
    warranty_days = serializers.IntegerField(min_value=0, default=0)
    is_active = serializers.BooleanField(default=True)

    def validate_sku(self, value: str) -> str:
        # توحيد شكل الـ SKU بأحرف كبيرة قبل فحص التكرار والحفظ
        normalized_sku = value.strip().upper()
        if is_sku_taken(normalized_sku):  # نستخدم selector للقراءة فقط
            raise serializers.ValidationError("رمز المنتج (SKU) مستخدم مسبقاً.")
        return normalized_sku

    def validate(self, attrs):
        # قاعدة عمل تسعيرية: سعر المقارنة (قبل الخصم) لا ينبغي أن يكون أقل من سعر البيع
        price = attrs.get("price_yer")
        compare_at = attrs.get("compare_at_price_yer")
        if compare_at is not None and price is not None and compare_at < price:
            raise serializers.ValidationError(
                {"compare_at_price_yer": "سعر المقارنة يجب أن يكون أكبر من أو يساوي سعر البيع."}
            )
        return attrs


# ============================================================
# 6) الفاحص المركّب الشامل (يجمع كل الجداول + الصور في فحص واحد)
# ============================================================

class CreateProductBundleInputSerializer(serializers.Serializer):
    master_part_mode = serializers.ChoiceField(choices=("existing", "new"))
    master_parts = serializers.DictField()
    part_numbers = serializers.DictField(required=False, allow_null=True)
    part_compatibilities = PartCompatibilityInputSerializer(many=True, required=False, default=list)
    products = ProductInputSerializer()
    product_images = ProductImageMetaInputSerializer(many=True, required=False, default=list)
    inventory = InventoryInputSerializer()
    inventory_movements = InventoryMovementInputSerializer(required=False, allow_null=True)
    # ImageField يتحقق عبر مكتبة Pillow من أن الملف صورة حقيقية وليس ملفاً ضاراً مقنّعاً
    image_files = serializers.ListField(
        child=serializers.ImageField(),
        required=False,
        default=list,
        max_length=MAX_PRODUCT_IMAGES,
    )

    def validate_image_files(self, files):
        for file_obj in files:
            # 1) فحص الحجم (5MB كحد أقصى)
            if file_obj.size > MAX_IMAGE_SIZE_BYTES:
                raise serializers.ValidationError(f"الصورة '{file_obj.name}' تتجاوز الحد الأقصى (5MB).")
            # 2) فحص نوع MIME
            if file_obj.content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
                raise serializers.ValidationError(f"نوع الصورة '{file_obj.name}' غير مدعوم.")
            # 3) فحص الامتداد
            ext = Path(file_obj.name).suffix.lower()
            if ext not in ALLOWED_IMAGE_EXTENSIONS:
                raise serializers.ValidationError(f"امتداد الصورة '{file_obj.name}' غير مسموح.")
        return files

    def validate(self, attrs):
        # نجمع أخطاء جميع الجداول في قاموس واحد كي تظهر كلها للمستخدم دفعة واحدة
        errors: dict = {}
        mode = attrs["master_part_mode"]
        raw_mp = attrs["master_parts"]
        raw_pn = attrs.get("part_numbers")

        if mode == "existing":
            # فحص القطعة المرجعية الموجودة
            mp_ser = ExistingMasterPartInputSerializer(data=raw_mp)
            if mp_ser.is_valid():
                master_part = mp_ser.validated_data["master_part"]
                attrs["resolved_master_part"] = master_part
            else:
                errors["master_parts"] = mp_ser.errors
                master_part = None

            # فحص رقم القطعة الموجود والتأكد أنه ينتمي لنفس القطعة المرجعية
            attrs["resolved_part_number"] = None
            if raw_pn and raw_pn.get("id") is not None:
                pn_ser = ExistingPartNumberInputSerializer(data=raw_pn)
                if pn_ser.is_valid():
                    part_number = pn_ser.validated_data["part_number"]
                    if master_part and part_number.master_part_id != master_part.id:
                        errors["part_numbers"] = ["رقم القطعة المحدد لا يتبع القطعة المرجعية المختارة."]
                    else:
                        attrs["resolved_part_number"] = part_number
                else:
                    errors["part_numbers"] = pn_ser.errors
        else:
            # وضع "new": فحص بيانات القطعة المرجعية الجديدة
            mp_ser = NewMasterPartInputSerializer(data=raw_mp)
            if mp_ser.is_valid():
                attrs["new_master_part_data"] = mp_ser.validated_data
            else:
                errors["master_parts"] = mp_ser.errors

            # رقم القطعة اختياري في الوضع الجديد، لكن إن أُرسل نتحقق من صحته كاملاً
            attrs["new_part_number_data"] = None
            if raw_pn:
                pn_ser = NewPartNumberInputSerializer(data=raw_pn)
                if pn_ser.is_valid():
                    attrs["new_part_number_data"] = pn_ser.validated_data
                else:
                    errors["part_numbers"] = pn_ser.errors

        # قاعدة محاسبية: إذا كانت الكمية الأولية > 0 يجب إرسال بيانات الحركة (أو نوعها)
        qty = attrs["inventory"]["quantity_on_hand"]
        if qty > 0 and not attrs.get("inventory_movements"):
            errors["inventory_movements"] = ["يجب تحديد نوع حركة المخزون عند إدخال كمية أكبر من صفر."]

        # لو وُجد أي خطأ في أي جدول، نوقِف العملية كلها هنا قبل أن نلمس قاعدة البيانات
        if errors:
            raise serializers.ValidationError(errors)

        return attrs


# ============================================================
# 7) محوّل الإخراج (OutputSerializer منفصل تماماً عن الإدخال)
# ============================================================

class ProductOutputSerializer(serializers.ModelSerializer):
    # جلب الرصيد مباشرةً من علاقة OneToOneField المسماة "inventory"
    quantity_on_hand = serializers.IntegerField(source="inventory.quantity_on_hand", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "sku",
            "product_name_ar",
            "is_active",
            "price_yer",
            "published_at",
            "quantity_on_hand",
        ]
        read_only_fields = fields  # يمنع استخدام هذا الكلاس للكتابة بالخطأ