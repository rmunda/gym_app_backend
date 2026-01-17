# accounts/authentication/firebase_auth.py

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from firebase_admin import auth
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

GymUser = get_user_model()


class FirebaseAuthentication(BaseAuthentication):
    """
    A custom authentication class to authenticate users based on their Firebase ID token.
    This class handles verification and maps the Firebase UID to a local Django user.
    """

    def authenticate(self, request):
        # 1. Extract the token from the Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header:
            return None  # No authentication attempt

        # Expected format: "Bearer <token>"
        try:
            id_token = auth_header.split(' ')[1]
        except IndexError:
            raise AuthenticationFailed('Token prefix missing or invalid.')

        # 2. Verify the Firebase ID token
        try:
            # This call verifies the token's signature and expiration using Google's servers
            decoded_token = auth.verify_id_token(id_token)
            uid = decoded_token.get('uid')

        except Exception as e:
            # This catches expired tokens, bad signatures, or network errors
            raise AuthenticationFailed(f'Invalid Firebase ID token: {e}')

        # 3. Find or Create the Django User Profile
        try:
            # Attempt to find the user based on the linked firebase_uid
            user = GymUser.objects.get(firebase_uid=uid)

            return user, decoded_token  # Django authentication returns (user, auth)

        except GymUser.DoesNotExist:
            # User is authenticated, but profile not created yet
            return AnonymousUser(), decoded_token # Important


# ---- Note ---- #
# This line >> return user, decoded_token: sets request.user->user, request.auth->decoded_token
# User.is_authenticated → always returns True , automatically if user is real
# AnonymousUser.is_authenticated → always returns False , automatically if anonymous
