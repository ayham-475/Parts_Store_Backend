import json
import logging

from django.db import IntegrityError
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from .serializers import CreateProductBundleInputSerializer, ProductOutputSerializer
from .services import create_product_bundle

logger = logging.getLogger(__name__)


@api_view(["GET"])
def reference_data_view(request):
    # تبقى هذه الدالة هنا لتلبية GET /api/v1/catalog/products/reference-data/ حتى نربطها بـ selectors.py
    return Response(
        {
            "categories": [],
            "partBrands": [],
            "masterParts": [],
            "vehicleBrands": [],
            "vehicleModels": [],
            "vehicleGenerations": [],
            "vehicleEngines": [],
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAdminUser])  # حماية: الأدمن فقط يُنشئ المنتجات (بدّلها مؤقتاً بـ AllowAny للتجربة المحلية فقط)
@parser_classes([MultiPartParser, FormParser])  # قبول FormData (JSON نصي + ملفات صور)
def product_list_create(request):
    # 1) قراءة وتفكيك نص JSON من حقل payload
    raw_payload = request.data.get("payload")
    if not raw_payload:
        return Response({"error": "حقل payload مفقود."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        payload = json.loads(raw_payload)
    except (json.JSONDecodeError, TypeError):
        return Response({"error": "صيغة JSON داخل payload غير صحيحة."}, status=status.HTTP_400_BAD_REQUEST)

    if not isinstance(payload, dict):  # حماية من إرسال مصفوفة [] أو رقم بدل كائن {}
        return Response({"error": "يجب أن يكون payload كائن JSON."}, status=status.HTTP_400_BAD_REQUEST)

    # 2) تمرير البيانات + الصور معاً لفاحص واحد مركّب
    input_serializer = CreateProductBundleInputSerializer(
        data={**payload, "image_files": request.FILES.getlist("images")}
    )
    if not input_serializer.is_valid():
        return Response(input_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # 3) استدعاء دالة الخدمة الواحدة (الـ view لا يعرف شيئاً عن ترتيب الجداول أو transactions)
    user = request.user if request.user.is_authenticated else None
    try:
        product = create_product_bundle(
            validated_data=input_serializer.validated_data,
            user=user,
        )
    except IntegrityError:
        # نسجّل الخطأ التفصيلي في السيرفر فقط، ونرد برسالة آمنة لا تُسرّب بنية القاعدة للمستخدم
        logger.exception("Database integrity error while creating product bundle.")
        return Response(
            {"error": "تعذر حفظ المنتج بسبب تعارض بيانات (تحقق من عدم تكرار SKU أو رقم القطعة)."},
            status=status.HTTP_409_CONFLICT,
        )

    # 4) إرجاع الرد عبر OutputSerializer المخصص للعرض فقط
    return Response(ProductOutputSerializer(product).data, status=status.HTTP_201_CREATED)