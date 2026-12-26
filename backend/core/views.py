from django.contrib.auth import authenticate, get_user_model, login
from django.db import transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core.models import Membership, Workspace
from core.serializers import LoginSerializer, RegistrationSerializer


User = get_user_model()

@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """
    Health check endpoint to verify that the application is running.
    """
    return JsonResponse(
        {
            "status": "ok",
            "service": "Northstar-api",
        }
    ) 



@api_view(["POST"])
@permission_classes([AllowAny])
def register_business_owner(request):
    """
    Register a new business owner and create their workspace.
    """
    serializer = RegistrationSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data

    with transaction.atomic():
        user = User.objects.create_user(
            username=data["email"],
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
        )

        workspace = Workspace.objects.create(
            name=data["business_name"],
        )

        Membership.objects.create(
            user=user,
            workspace=workspace,
            role=Membership.Role.OWNER,
        )

    return Response(
        {
            "message": "Business owner registered successfully.",
            "user": {
                "id": user.id,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
            },
            "workspace": {
                "id": workspace.id,
                "name": workspace.name,
            },
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login_user(request):
    """
    Authenticate a user using email and password.
    """
    serializer = LoginSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    email = serializer.validated_data["email"]
    password = serializer.validated_data["password"]

    user_record = User.objects.filter(email__iexact=email).first()

    if user_record is None:
        return Response(
            {"detail": "Invalid email or password."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = authenticate(
        request,
        username=user_record.username,
        password=password,
    )

    if user is None:
        return Response(
            {"detail": "Invalid email or password."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    login(request, user)

    return Response(
        {
            "message": "Login successful.",
            "user": {
                "id": user.id,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
            },
        },
        status=status.HTTP_200_OK,
    )

@api_view(["GET"])
@permission_classes([AllowAny])
def csrf_token(request):
    """
    Provide a CSRF token for frontend authentication requests.
    """
    return Response(
        {"csrfToken": get_token(request)},
        status=status.HTTP_200_OK,
    )