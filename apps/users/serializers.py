from rest_framework import serializers
from .models import CustomUser



class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        # أضف is_staff و is_superuser هنا ليتم إرجاعها في الـ JSON
        fields = ['id', 'username', 'email', 'is_staff', 'is_superuser', 'is_active']

