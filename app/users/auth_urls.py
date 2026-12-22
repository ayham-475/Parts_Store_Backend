from django.contrib import admin
from django.urls import path, include
from . import views

urlpatterns = [

    # مسارات المصادقة والأمان
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),

    
    # مسارات بيانات الحساب والإعدادات
   
]