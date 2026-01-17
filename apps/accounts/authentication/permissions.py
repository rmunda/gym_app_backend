from rest_framework.permissions import BasePermission
from django.contrib.auth.models import AnonymousUser

class IsFirebaseAuthenticated(BasePermission):
    """
    Allows access if Firebase token is valid,
    even if Django profile does not exist yet.
    """

    def has_permission(self, request, view):
        return hasattr(request, 'auth') and request.auth is not None
