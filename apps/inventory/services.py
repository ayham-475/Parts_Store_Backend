import logging
import re
import uuid
from pathlib import Path

from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone

from apps.inventory.services import initialize_product_inventory

from .models import (
    MasterPart,
    PartCompatibility,
    PartNumber,
    Product,
    ProductImage,
)

logger = logging.getLogger(__name__)


# دوال مساعدة خاصة لكل جدول (تبدأ بـ _ ليعرف المطورون أنها تُستدعى داخل الموزّع فقط)

def _create_master_part(data: dict) -> MasterPart:
    return MasterPart.objects.create(**data, is_active=True)


def _create_part_number(master_part: MasterPart, data: dict) -> PartNumber:
    # تنظيف الرقم الموحّد في السيرفر دائماً (إزالة الشرطات والمسافات وتكبير الحروف للبحث الدقيق)
    normalized = re.sub(r"[^A-Za-z0-9]", "", data["part_number"]).upper()
    return PartNumber.objects.create(
        master_part=master_part,
        part_brand=data.get("part_brand"),
        part_number=data["part_number"],
        normalized_number=normalized,
        number_type=data["number_type"],
        notes=data.get("notes") or None,
    )


def _create_compatibilities(master_part: MasterPart, rows: list[dict]) -> None:
    if not rows:
        return
    # bulk_create أسرع من تكرار create لأنها تحفظ كل التوافقات في استعلام SQL واحد
    PartCompatibility.objects.bulk_create([
        PartCompatibility(master_part=master_part, **row)
        for row in rows
    ])


def _create_product(
    master_part: MasterPart,
    part_number: PartNumber | None,
    data: dict,
) -> Product:
    is_active = data.get("is_active", True)
    return Product.objects.create(
        master_part=master_part,
        part_number=part_number,
        part_brand=data.get("part_brand"),
        sku=data["sku"],  # مُوحَّد مسبقاً في ProductInputSerializer
        product_name_ar=data["product_name_ar"],
        product_name_en=data.get("product_name_en") or None,
        product_description=data.get("product_description") or None,
        part_condition=data["part_condition"],
        quality_grade=data["quality_grade"],
        price_yer=data["price_yer"],
        compare_at_price_yer=data.get("compare_at_price_yer"),
        origin_country=data.get("origin_country") or None,
        warranty_days=data.get("warranty_days", 0),
        is_active=is_active,
        published_at=timezone.now() if is_active else None,  # تسجيل وقت النشر تلقائياً عند التفعيل
    )


def _save_product_images(
    product: Product,
    image_files: list,
    images_meta: list[dict],
    saved_paths: list[str],
) -> None:
    # نضمن وجود صورة رئيسية واحدة على الأقل إذا رفع المستخدم صوراً ولم يحدد أي منها
    has_primary = any(meta.get("is_primary") for meta in images_meta)

    for index, file_obj in enumerate(image_files):
        meta = images_meta[index] if index < len(images_meta) else {}

        # استخدام UUID بدلاً من اسم الملف الأصلي يمنع تصادم الأسماء وثغرة Path Traversal
        ext = Path(file_obj.name).suffix.lower() or ".jpg"
        safe_filename = f"products/{uuid.uuid4().hex}{ext}"

        saved_path = default_storage.save(safe_filename, file_obj)
        saved_paths.append(saved_path)  # نسجّل المسار فوراً لنحذفه تلقائياً لو فشل أي سطر بعده

        ProductImage.objects.create(
            product=product,
            image_url=default_storage.url(saved_path),
            alt_text=meta.get("alt_text") or None,
            is_primary=bool(meta.get("is_primary", False)) or (not has_primary and index == 0),
            sort_order=int(meta.get("sort_order", index)),
        )


def _cleanup_saved_files(saved_paths: list[str]) -> None:
    # حذف الملفات المرفوعة عند فشل قاعدة البيانات لمنع تراكم صور يتيمة (Orphan Files)
    for path in saved_paths:
        try:
            default_storage.delete(path)
        except Exception:
            # نسجّل التحذير فقط حتى لا نُخفي الخطأ الأصلي القادم من قاعدة البيانات
            logger.warning("Failed to delete orphan image file: %s", path)


# الدالة الموزّعة الرئيسية (نقطة الدخول الوحيدة التي يستدعيها views.py)

@transaction.atomic  # لو رفع أي سطر استثناء، تتراجع قاعدة البيانات تلقائياً بدون set_rollback
def create_product_bundle(*, validated_data: dict, user) -> Product:
    saved_paths: list[str] = []

    try:
        # [1] master_parts + part_numbers + part_compatibilities
        if validated_data["master_part_mode"] == "existing":
            master_part = validated_data["resolved_master_part"]
            part_number = validated_data.get("resolved_part_number")
        else:
            master_part = _create_master_part(validated_data["new_master_part_data"])
            pn_data = validated_data.get("new_part_number_data")
            part_number = _create_part_number(master_part, pn_data) if pn_data else None
            _create_compatibilities(master_part, validated_data.get("part_compatibilities", []))

        # [2] products
        product = _create_product(master_part, part_number, validated_data["products"])

        # [3] inventory + inventory_movements (ننفّذها قبل رفع الصور حتى لا نكتب ملفاً على القرص لو فشل المخزون)
        initialize_product_inventory(
            product=product,
            inventory_data=validated_data["inventory"],
            movement_data=validated_data.get("inventory_movements"),
            user=user,
        )

        # [4] product_images (آخر خطوة في الحفظ)
        image_files = validated_data.get("image_files", [])
        if image_files:
            _save_product_images(
                product=product,
                image_files=image_files,
                images_meta=validated_data.get("product_images", []),
                saved_paths=saved_paths,
            )

    except Exception:
        # أي خطأ في أي خطوة: نحذف الصور التي كُتبت على القرص، ثم نعيد رفع الخطأ ليتراجع atomic
        _cleanup_saved_files(saved_paths)
        raise

    return product