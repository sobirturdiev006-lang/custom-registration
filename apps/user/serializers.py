from django.contrib.auth import authenticate
from django.contrib.auth.models import update_last_login
from django.contrib.auth.password_validation import validate_password
from django.core.validators import FileExtensionValidator
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError, PermissionDenied, NotFound
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import AccessToken

from .models import User, VIA_EMAIL, VIA_PHONE, NEW, CODE_VERIFIED, DONE, PHOTO_DONE, Todo
from apps.shared.utiliy import send_email, check_user_type


class SignupSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)
    email = serializers.EmailField(required=True, write_only=True)
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    class Meta:
        model = User
        fields = ('id', 'auth_type', 'auth_status', 'email', 'username', 'password')
        extra_kwargs = {
            'auth_type': {'read_only': True, 'required': False},
            'auth_status': {'read_only': True, 'required': False},
        }

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise ValidationError({
                'success': False,
                'message': "Bu email allaqachon ro'yxatdan o'tgan!"
            })
        return value

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise ValidationError({
                'success': False,
                'message': "Bu username allaqachon band. Boshqa username tanlang!"
            })
        if len(value) < 5 or len(value) > 30:
            raise ValidationError({
                'success': False,
                'message': "Username 5 dan 30 belgigacha bo'lishi kerak!"
            })
        if value.isdigit():
            raise ValidationError({
                'success': False,
                'message': "Username faqat raqamlardan iborat bo'lishi mumkin emas!"
            })
        return value

    def create(self, validated_data):
        email = validated_data.get('email')
        password = validated_data.pop('password')

        user = User(
            email=email,
            username=validated_data.get('username'),
            auth_type=VIA_EMAIL,
        )
        user.set_password(password)
        user.email = email.lower()
        user.check_username()  # agar username bo'lsa o'zgarmaydi
        User.objects.filter(pk=user.pk).update() if user.pk else None
        user.save()

        code = user.create_verify_code(VIA_EMAIL)
        send_email(user.email, code)

        return user

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.update(instance.token())
        return data


class ChangeUserInformation(serializers.Serializer):
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)
    username = serializers.CharField(required=False)
    password = serializers.CharField(required=False, write_only=True)
    confirm_password = serializers.CharField(required=False, write_only=True)

    def validate_username(self, username):
        if len(username) < 5 or len(username) > 30:
            raise ValidationError({
                'message': "Username 5 dan 30 belgigacha bo'lishi kerak!"
            })
        if username.isdigit():
            raise ValidationError({
                'message': "Username faqat raqamlardan iborat bo'lishi mumkin emas!"
            })
        request = self.context.get('request')
        if request and User.objects.filter(username__iexact=username).exclude(pk=request.user.pk).exists():
            raise ValidationError({
                'message': "Bu username allaqachon band. Boshqa username tanlang!"
            })
        return username

    def validate(self, data):
        password = data.get('password')
        confirm_password = data.get('confirm_password')

        if password or confirm_password:
            if password != confirm_password:
                raise ValidationError({
                    'message': "Parollar bir-biriga mos emas!"
                })
            if password:
                validate_password(password)

        return data

    def update(self, instance, validated_data):
        instance.first_name = validated_data.get('first_name', instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.username = validated_data.get('username', instance.username)

        if validated_data.get('password'):
            instance.set_password(validated_data.get('password'))

        if instance.auth_status == CODE_VERIFIED:
            instance.auth_status = DONE
        instance.save()
        return instance


class ChangeUserPhotoSerializer(serializers.Serializer):
    photo = serializers.ImageField(validators=[
        FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'heic', 'heif'])
    ])

    def update(self, instance, validated_data):
        photo = validated_data.get('photo')
        if photo:
            instance.photo = photo
            instance.auth_status = PHOTO_DONE
            instance.save()
        return instance



class LoginSerializer(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop('username', None)
        self.fields['userinput'] = serializers.CharField(required=True)
        self.fields['password'] = serializers.CharField(required=True, write_only=True)

    def auth_validate(self, data):
        user_input = data.get('userinput', '').strip()

        input_type = check_user_type(user_input)

        if input_type == 'username':
            user = self._get_user(username__iexact=user_input)
        elif input_type == 'email':
            user = self._get_user(email__iexact=user_input)
        elif input_type == 'phone':
            user = self._get_user(phone_number=user_input)
        else:
            raise ValidationError({
                'success': False,
                'message': "Username yoki email kiriting!"
            })

        if user.auth_status in [NEW, CODE_VERIFIED]:
            raise ValidationError({
                'success': False,
                'message': "Avval ro'yxatdan to'liq o'ting (email tasdiqlang)!"
            })

        authenticated_user = authenticate(username=user.username, password=data.get('password'))
        if authenticated_user is None:
            raise ValidationError({
                'success': False,
                'message': "Parol noto'g'ri!"
            })
        self.user = authenticated_user

    def validate(self, data):
        self.auth_validate(data)
        if self.user.auth_status not in [DONE, PHOTO_DONE]:
            raise PermissionDenied("Siz login qila olmaysiz, ro'yxatdan to'liq o'ting!")
        result = self.user.token()
        result['auth_status'] = self.user.auth_status
        result['full_name'] = self.user.full_name
        return result

    def _get_user(self, **kwargs):
        try:
            return User.objects.get(**kwargs)
        except User.DoesNotExist:
            raise ValidationError({
                'success': False,
                'message': "Bunday foydalanuvchi topilmadi!"
            })



class LoginRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        access_token_instance = AccessToken(data['access'])
        user_id = access_token_instance['user_id']
        user = get_object_or_404(User, id=user_id)
        update_last_login(None, user)
        return data



class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True)



class ForgotPasswordSerializer(serializers.Serializer):
    email_or_phone = serializers.CharField(write_only=True, required=True)

    def validate(self, attrs):
        email_or_phone = attrs.get('email_or_phone')
        if not email_or_phone:
            raise ValidationError({
                'success': False,
                'message': "Email yoki telefon raqam talab qilinadi!"
            })
        user = User.objects.filter(
            Q(phone_number=email_or_phone) | Q(email__iexact=email_or_phone)
        ).first()
        if not user:
            raise NotFound(detail="Bunday foydalanuvchi topilmadi!")
        attrs['user'] = user
        return attrs



class ResetPasswordSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    password = serializers.CharField(min_length=8, write_only=True, required=True)
    confirm_password = serializers.CharField(min_length=8, write_only=True, required=True)

    def validate(self, data):
        password = data.get('password')
        confirm_password = data.get('confirm_password')
        if password != confirm_password:
            raise ValidationError({
                'success': False,
                'message': "Parollar mos kelmadi!"
            })
        validate_password(password)
        return data

    def update(self, instance, validated_data):
        instance.set_password(validated_data.get('password'))
        instance.save()
        return instance



class UserProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'full_name', 'email', 'phone_number', 'photo', 'user_roles', 'auth_status']

    def get_full_name(self, obj):
        return obj.full_name



class TodoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Todo
        fields = ['id', 'title', 'content', 'status', 'priority', 'deadline', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


