import json

from rest_framework import status
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def reference_data_view(request):
    print("requst ", request)


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def product_list_create(request):
    raw_payload = request.data.get("payload")
    if not raw_payload:
        return Response(
            {"error": "Missing payload field."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        payload = json.loads(raw_payload)
    except json.JSONDecodeError:
        return Response(
            {"error": "Invalid JSON in payload."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Safe to inspect in your terminal:
    print("PAYLOAD:", payload.get("part_compatibilities"))
    print("IMAGES:", request.FILES.getlist("images"))

    # Call your service here, or return a response right away while testing:
    return Response(
        {"message": "Data received successfully"},
        status=status.HTTP_200_OK,
    )