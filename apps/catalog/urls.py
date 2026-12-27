from django.urls import path
from . import views
urlpatterns = [
    
path("products/reference-data/", views.reference_data_view, name="product-reference-data"),
    path("products/", views.product_list_create, name="create-product"),

]
