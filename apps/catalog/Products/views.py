from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .selectors import (
    get_all_products,
    get_product_by_id,
    search_products,
)
from .serializers import ProductSerializer
from .services import (
    create_product,
    delete_product,
    update_product,
)


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def product_list_create(request):
    print("requst ",request)
    # GET: list all active products or search by ?search=...
     
   
@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def product_detail(request, product_id):
    product = get_product_by_id(product_id)
    if product is None:
        return Response(
            {"error": "المنتج غير موجود."},
            status=status.HTTP_404_NOT_FOUND,
        )

    # GET: get one product
    if request.method == "GET":
        serializer = ProductSerializer(product)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # PUT / PATCH: update product
    if request.method in ("PUT", "PATCH"):
        is_partial = request.method == "PATCH"
        serializer = ProductSerializer(
            product,
            data=request.data,
            partial=is_partial,
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        updated_product = update_product(product, serializer.validated_data)
        return Response(
            ProductSerializer(updated_product).data,
            status=status.HTTP_200_OK,
        )

    # DELETE: deactivate (soft-delete) product
    delete_product(product)
    return Response(
        {"message": "تم تعطيل المنتج بنجاح."},
        status=status.HTTP_200_OK,
    )