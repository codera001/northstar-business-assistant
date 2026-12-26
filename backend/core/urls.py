from django.urls import path

from .views import health_check, register_business_owner, login_user, csrf_token

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("register/", register_business_owner, name="register-business-owner"),
    path("login/", login_user, name="login"),
    path("csrf/", csrf_token, name="csrf-token"),
]   