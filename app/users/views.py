from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_exempt    
from django.contrib.auth import authenticate   #: دالة ذكية من ديجانغو تأخذ الإيميل والباسورد، وتقوم بفحصهما وتشفيرهما برمجياً لمطابقتهما مع المخزن في قاعدة البيانات.
from .serializers import UserSerializer

from .selectors import get_user_by_identifier
from .services import login_service



User = get_user_model()

@csrf_exempt
@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    data = request.data

    # 1. استقبال الحقول المسموح بها فقط (وتجاهل user_role و status والتواريخ)
    email = str(data.get("email") or "").strip().lower()
    username = str(data.get("username") or email).strip().lower()
    phone = str(data.get("phone") or "").strip()
    full_name = str(data.get("full_name") or "").strip()
    password = data.get("password") or ""

    if not isinstance(password, str):
        return Response(
            {"error": "كلمة المرور يجب أن تكون نصاً."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 2. التحقق من الحقول الأساسية المطلوبة
    if not email or not password:
        return Response(
            {"error": "البريد الإلكتروني وكلمة المرور مطلوبان."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 3. التحقق من عدم تكرار البريد أو اسم المستخدم
    if User.objects.filter(email__iexact=email).exists():
        return Response(
            {"error": "هذا البريد الإلكتروني مسجل مسبقاً."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if User.objects.filter(username__iexact=username).exists():
        return Response(
            {"error": "اسم المستخدم مستخدم مسبقاً."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 4. التحقق من قوة كلمة المرور
    try:
        validate_password(password)
    except ValidationError as exc:
        return Response(
            {"error": exc.messages},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 5. إنشاء الحساب وتوليد التوكن
    try:
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            phone=phone,
            first_name=full_name,
        )
        token, _ = Token.objects.get_or_create(user=user)
    except IntegrityError:
        return Response(
            {"error": "توجد بيانات مكررة، تحقق من البريد الإلكتروني أو اسم المستخدم."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 6. إرجاع بيانات المستخدم الآمنة (الباك إند هو من يحدد الدور والحالة)
    user_data = {
        "id": str(user.id),
        "username": user.username,
        "full_name": user.first_name,
        "email": user.email,
        "phone": user.phone,
        "user_role": "admin" if user.is_staff else "customer",
        "status": "active" if user.is_active else "inactive",
    }

    return Response(
        {
            "user": user_data,
            "token": token.key,
        },
        status=status.HTTP_201_CREATED,
    )

# منطق تسجيل الدخول للمستخدم
@csrf_exempt
@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    data = request.data
    identifier = data.get("identifier")
    password = data.get("password")

    if not identifier or not password:
        return Response(
            {"error": "رقم الهاتف و كلمة المرور غير صحيحان"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user, token = login_service(identifier=identifier, password=password)

    if user is not None:
        user_data = UserSerializer(user).data
        return Response(
            {
                "token": token.key,
                "user": user_data,
            },
            status=status.HTTP_200_OK,
        )
    else:
        return Response(
            {"error": "البريد الإلكتروني أو كلمة المرور غير صحيحة."},
            status=status.HTTP_401_UNAUTHORIZED,
        )