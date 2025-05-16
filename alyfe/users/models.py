from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from utils.common_model import common_model

# Create your models here.


class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user


class ROLE_CHOICES(models.TextChoices):
    USER = "user", "User"
    ADMIN = "admin", "Admin"


class STATUS_CHOICES(models.TextChoices):
    ACTIVE = "active", "Active"
    INACTIVE = "inactive", "Inactive"



class  SOCIAL_SIGNUP_CHOICES (models.TextChoices):
    GOOGLE = "google", "Google"
    FACEBOOK = "facebook", "Facebook"
    APPLE = "apple", "Apple"
    OTHER = "other", "Other"
    
    
    

class User(AbstractBaseUser, common_model):
    fullname = models.CharField(max_length=255,null=True,blank=True)
    email = models.EmailField(unique=True ,null=True,blank=True)
    is_email_verified = models.BooleanField(default=False)
    phone_no = models.CharField(max_length=20,null=True,blank=True, unique=True)
    country_code = models.CharField(max_length=20,null=True,blank=True)
    is_phone_verified = models.BooleanField(default=False)
    profile_pic_url = models.TextField(blank=True, null=True)
    role = models.CharField(choices=ROLE_CHOICES, default="user")
    status = models.CharField(choices=STATUS_CHOICES, default="active")
    social_signup_type = models.CharField(
        max_length=20, choices=SOCIAL_SIGNUP_CHOICES, blank=True, null=True
    )
    social_signup_id = models.CharField(max_length=255, blank=True, null=True)
    is_alive = models.BooleanField(default=True)
    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["fullname", "phone_no"]

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]


class DEVICE_CHOICES(models.TextChoices):
    MOBILE = "mobile", "Mobile"
    TABLET = "tablet", "Tablet"
    DESKTOP = "desktop", "Desktop"


class OS_CHOICES(models.TextChoices):
    ANDROID = "android", "Android"
    IOS = "ios", "iOS"
    WINDOWS = "windows", "Windows"
    LINUX = "linux", "Linux"


class UserDevice(common_model):
    user_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    device_id = models.CharField(max_length=255, blank=True, null=True)
    device_type = models.CharField(choices=DEVICE_CHOICES, default="mobile")
    device_token = models.CharField(max_length=255, blank=True, null=True)
    os = models.CharField(choices=OS_CHOICES, default="android")

    class Meta:
        db_table = "user_device"
        ordering = ["-created_at"]
        unique_together = ("user_id", "device_id")


class Sessions(common_model):
    user_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    user_device_id = models.ForeignKey(
        UserDevice, on_delete=models.CASCADE, db_column="device_id", null=True
    )
    access_token = models.TextField()
    refresh_token = models.TextField()

    class Meta:
        db_table = "users_sessions"
        ordering = ["-created_at"]


class DELIVERY_METHOD(models.TextChoices):
    SMS = "sms", "SMS"
    EMAIL = "email", "Email"


class OTPRequests(common_model):
    user_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    otp_type = models.CharField(max_length=255)
    otp = models.CharField(max_length=6)
    delivery_method = models.CharField(choices=DELIVERY_METHOD, default="email")
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = "otp_requests"
        ordering = ["created_at"]


class Guardians(common_model):
    user_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id", related_name="guardians_of_me")
    guardian_id = models.ForeignKey(
        User, on_delete=models.CASCADE, db_column="guardian_id", related_name="my_guardians"
    )

    class Meta:
        db_table = "guardians"
        ordering = ["-created_at"]