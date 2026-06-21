from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError, NotFound
from rest_framework.generics import UpdateAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.exceptions import TokenError

from apps.shared.utiliy import send_email, check_email_or_phone
from .models import User, NEW, CODE_VERIFIED, VIA_EMAIL, VIA_PHONE, Todo
from .serializers import (
    SignupSerializer, ChangeUserInformation, ChangeUserPhotoSerializer,
    LoginSerializer, LoginRefreshSerializer, LogoutSerializer,
    ResetPasswordSerializer, ForgotPasswordSerializer,
    UserProfileSerializer, TodoSerializer
)



class CreateUserAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = SignupSerializer



class VerifyAPIView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request, *args, **kwargs):
        user = request.user
        code = request.data.get('code')

        if not code:
            raise ValidationError({'message': "Tasdiqlash kodi kiritilmagan!"})

        self.check_verify(user, code)
        return Response({
            "success": True,
            "auth_status": user.auth_status,
            "access": user.token()['access'],
            "refresh": user.token()['refresh_token']
        })

    @staticmethod
    def check_verify(user, code):
        verifies = user.verify_codes.filter(
            expiration_time__gte=timezone.now(),
            code=code,
            is_confirmed=False
        )
        if not verifies.exists():
            raise ValidationError({
                "message": "Tasdiqlash kodingiz xato yoki muddati o'tgan!"
            })
        verifies.update(is_confirmed=True)
        if user.auth_status == NEW:
            user.auth_status = CODE_VERIFIED
            user.save()
        return True



class GetNewVerification(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        self.check_verification(user)

        if user.auth_type == VIA_EMAIL:
            code = user.create_verify_code(VIA_EMAIL)
            send_email(user.email, code)
        elif user.auth_type == VIA_PHONE:
            code = user.create_verify_code(VIA_PHONE)
            send_email(user.phone_number, code)
        else:
            raise ValidationError({"message": "Email yoki telefon raqami topilmadi!"})

        return Response({
            "success": True,
            "message": "Tasdiqlash kodi qayta yuborildi."
        })

    @staticmethod
    def check_verification(user):
        verifies = user.verify_codes.filter(
            expiration_time__gte=timezone.now(),
            is_confirmed=False
        )
        if verifies.exists():
            raise ValidationError({
                "message": "Oldingi kod hali amal qiladi. Biroz kuting."
            })



class ChangeUserInformationView(UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangeUserInformation
    http_method_names = ['patch', 'put']

    def get_object(self):
        return self.request.user

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return Response({
            'success': True,
            "message": "Ma'lumotlar muvaffaqiyatli yangilandi",
            'auth_status': request.user.auth_status,
        }, status=200)

    def partial_update(self, request, *args, **kwargs):
        super().partial_update(request, *args, **kwargs)
        return Response({
            'success': True,
            "message": "Ma'lumotlar muvaffaqiyatli yangilandi",
            'auth_status': request.user.auth_status,
        }, status=200)



class ChangeUserPhotoView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, *args, **kwargs):
        serializer = ChangeUserPhotoSerializer(data=request.data)
        if serializer.is_valid():
            serializer.update(request.user, serializer.validated_data)
            return Response({
                'success': True,
                'message': "Rasm muvaffaqiyatli o'zgartirildi"
            }, status=200)
        return Response(serializer.errors, status=400)



class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer



class LoginRefreshView(TokenRefreshView):
    serializer_class = LoginRefreshSerializer



class LogOutView(APIView):
    serializer_class = LogoutSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            refresh_token = request.data['refresh']
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({
                'success': True,
                'message': "Tizimdan muvaffaqiyatli chiqdingiz"
            }, status=205)
        except TokenError:
            return Response({
                'success': False,
                'message': "Token yaroqsiz yoki eskirgan"
            }, status=400)



class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    serializer_class = ForgotPasswordSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        email_or_phone = serializer.validated_data.get('email_or_phone')
        user = serializer.validated_data.get('user')

        if check_email_or_phone(email_or_phone) == 'phone':
            code = user.create_verify_code(VIA_PHONE)
            send_email(email_or_phone, code)
        elif check_email_or_phone(email_or_phone) == 'email':
            code = user.create_verify_code(VIA_EMAIL)
            send_email(email_or_phone, code)

        return Response({
            "success": True,
            'message': "Tasdiqlash kodi muvaffaqiyatli yuborildi",
            "access": user.token()['access'],
            "refresh": user.token()['refresh_token'],
            "user_status": user.auth_status,
        }, status=200)



class ResetPasswordView(UpdateAPIView):
    serializer_class = ResetPasswordSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['patch', 'put']

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        try:
            user = User.objects.get(id=response.data.get('id'))
        except ObjectDoesNotExist:
            raise NotFound(detail='Foydalanuvchi topilmadi')
        return Response({
            'success': True,
            'message': "Parol muvaffaqiyatli o'zgartirildi",
            'access': user.token()['access'],
            'refresh': user.token()['refresh_token'],
        })



class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)



class TodoListCreateView(ListCreateAPIView):
    serializer_class = TodoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Todo.objects.filter(user=self.request.user)
        s = self.request.query_params.get('status')
        p = self.request.query_params.get('priority')
        q = self.request.query_params.get('q')

        if s is not None:
            qs = qs.filter(status=s)
        if p is not None:
            qs = qs.filter(priority=p)
        if q is not None:
            qs = qs.filter(title__icontains=q)

        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)



class TodoDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = TodoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Todo.objects.filter(user=self.request.user)
