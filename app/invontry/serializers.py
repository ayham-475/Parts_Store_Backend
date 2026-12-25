from rest_framework import serializers

from .models import CustomUser


class LoginInputSerializer(serializers.Serializer):
    identifier = serializers.CharField(
        max_length=255,
        trim_whitespace=True,
    )
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,  # مهم: لا نحذف مسافات قد تكون مقصودة داخل كلمة المرور
        style={"input_type": "password"},
    )


class UserOutputSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = (
            "id",
            "full_name",
            "email",
            "phone",
            "is_staff",
            "last_login",
        )
        read_only_fields = fields


class StaffUserOutputSerializer(UserOutputSerializer):
    groups = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="name",
    )

    class Meta(UserOutputSerializer.Meta):
        fields = UserOutputSerializer.Meta.fields + ("is_superuser", "groups")
        read_only_fields = fields


class LoginOutputSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserOutputSerializer()


class StaffLoginOutputSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = StaffUserOutputSerializer()