from .models import Product


def is_sku_taken(sku: str) -> bool:
    # نفحص هل رمز SKU موجود مسبقاً (بعد توحيد الحالة) بدون أي تعديل على قاعدة البيانات
    # نستخدم exists() لأنها أسرع استعلام ممكن في SQL (تتوقف عند أول تطابق)
    return Product.objects.filter(sku__iexact=sku.strip()).exists()