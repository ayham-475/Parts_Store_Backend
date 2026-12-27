from rest_framework import serializers

from .models import InventoryMovement


class InventoryInputSerializer(serializers.Serializer):
    # نفصل InputSerializer عن ModelSerializer لمنع ثغرة Mass Assignment
    # لاحظ: لا نقبل quantity_reserved من الفرونت إند عند إنشاء منتج جديد (أمان أعمال)
    # ولاحِظ أيضاً: shelf_location سيُتجاهل تلقائياً حتى تضيف عموده في Inventory لاحقاً
    quantity_on_hand = serializers.IntegerField(min_value=0, default=0)  # يمنع الأرقام السالبة تلقائياً
    low_stock_threshold = serializers.IntegerField(min_value=0, default=0)  # حد التنبيه منخفض المخزون


class InventoryMovementInputSerializer(serializers.Serializer):
    # يتحقق من أن movement_type من القيم المسموحة فقط داخل InventoryMovement.MovementType
    movement_type = serializers.ChoiceField(choices=InventoryMovement.MovementType.choices)
    # الملاحظة اختيارية وتسمح بالنص الفارغ "" أو null
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=1000)