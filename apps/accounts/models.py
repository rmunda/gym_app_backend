from django.db import models

# Create your models here.

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager


class GymUserManager(BaseUserManager):
    """
    Custom manager for GymUser model.
    Since Firebase handles passwords, we can simplify the create_user process.
    """

    def create_user(self, username, email=None, password=None, first_name=None, last_name=None, **extra_fields):
        # We don't require email or password if creating a user based on Firebase UID,
        # but the manager requires a unique identifier. We default to the UID.
        if not username:
            raise ValueError("Username is required")
        user = self.model(username=username,
                          first_name=first_name,
                          last_name=last_name,
                          email=email, **extra_fields)
        if password:
            user.set_password(password)  # Hash password
        else:
            user.set_unusable_password()  # For Firebase users
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(username, email, password, **extra_fields)


class GymUser(AbstractBaseUser, PermissionsMixin):
    """
    The Custom User Model for the Gym App.
    Links the local profile to the external Firebase identity.
    """
    # CRITICAL: The link to Firebase Auth
    firebase_uid = models.CharField(max_length=128, unique=True, null=True, blank=True)

    username = models.CharField(max_length=150, unique=True)  # <-- REQUIRED

    # Business Role Definition (Crucial for Authorization)
    ROLE_CHOICES = [
        ('CUSTOMER', 'Customer'),
        ('STAFF', 'Staff'),
        ('ADMIN', 'Admin'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='CUSTOMER')

    # Standard Django fields
    email = models.EmailField(unique=True, null=True, blank=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    # ADD THESE FIELDS TO SATISFY django-appointment's REQUIREMENTS:
    first_name = models.CharField(max_length=150, blank=True, null=True)
    last_name = models.CharField(max_length=150, blank=True, null=True)

    # Required fields for Custom User Model
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'firebase_uid']

    objects = GymUserManager()

    def __str__(self):
        return self.email or self.firebase_uid or 'New User'

    # Helper methods for roles (optional but good practice)
    def is_customer(self):
        return self.role == 'CUSTOMER'

    def is_staff_member(self):
        return self.role in ('STAFF', 'ADMIN')
