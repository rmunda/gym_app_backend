from django.contrib import admin

# Register your models here.

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

GymUser = get_user_model()


# --- Custom Admin Form/Fieldsets (Optional but Recommended) ---
# Define how the fields appear in the Admin change form
class GymUserAdmin(UserAdmin):
    """
    Customizing the UserAdmin to include the 'firebase_uid' and 'role' fields.
    """
    # Define the fields shown on the list page
    list_display = ('id', 'firebase_uid', 'email', 'role', 'is_staff', 'is_active')

    # Allow filtering by role and status
    list_filter = ('role', 'is_staff', 'is_active')

    # Define the fields that can be searched
    search_fields = ('firebase_uid', 'email')

    # Define the fields shown on the detail page (change form)
    fieldsets = (
        (None, {'fields': ('email', 'password')}),  # Django Admin Login fields
        ('Firebase & Role', {'fields': ('firebase_uid', 'role')}),  # Custom fields
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important Dates', {'fields': ('last_login',)}),
    )

    # Ensures the custom manager is used and the user creation form is correct
    ordering = ('email',)

    # We use a simplified add form since Firebase handles the initial client creation
    # But UserAdmin requires an add form to be defined.
    # Note: If you want to use the admin to *create* a user manually,
    # you'd define a custom UserCreationForm here.

    # Add form fields are often kept minimal or customized further.
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'role', 'firebase_uid', 'password')
        }),
    )

    readonly_fields = ("last_login", "date_joined")


# --- Register the Model ---
admin.site.register(GymUser, GymUserAdmin)
