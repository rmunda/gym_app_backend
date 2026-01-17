from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
# Import necessary database exceptions and transaction manager
from django.db import IntegrityError, OperationalError, transaction
from django.contrib.auth import get_user_model
import time
from django.db.models import Q

from .user_profile_serializer import UserProfileSerializer
# NOTE: Ensure this path is correct for your project
from apps.accounts.authentication.firebase_auth import FirebaseAuthentication
from ..authentication.permissions import IsFirebaseAuthenticated

GymUser = get_user_model()


# --- Helper function for robust database write ---
def create_profile_with_retry(firebase_uid, email, first_name=None, last_name=None):
    """
    Attempts to create the GymUser profile with a simple retry mechanism
    to handle transient database failures (OperationalError).

    Returns: (user_instance, is_newly_created: bool)
    """
    MAX_RETRIES = 3
    RETRY_DELAY_SECONDS = 0.5

    for attempt in range(MAX_RETRIES):
        try:
            # Use transaction.atomic() to ensure the operation is all-or-nothing
            with transaction.atomic():
                # Check for existing user first (race condition prevention)
                user_instance = GymUser.objects.filter(Q(firebase_uid=firebase_uid) | Q(email=email)).first()
                if user_instance:
                    user_instance.firebase_uid = firebase_uid
                    user_instance.save(update_fields=["firebase_uid"])  # Link user account with same email as one
                    return user_instance, False  # User exists, is_newly_created=False

                # Attempt to create the new user profile
                new_user = GymUser.objects.create(
                    firebase_uid=firebase_uid,
                    email=email,
                    username=f"firebase_{firebase_uid}",
                    role='CUSTOMER',  # Default role
                    is_active=True,
                    first_name=first_name,
                    last_name=last_name
                )
                return new_user, True  # User created, is_newly_created=True

        except OperationalError:
            # Catch transient database errors (e.g., connection timed out, temporary lock)
            if attempt < MAX_RETRIES - 1:
                print(
                    f"Database OperationalError. Retrying in {RETRY_DELAY_SECONDS}s (Attempt {attempt + 1}/{MAX_RETRIES})")
                time.sleep(RETRY_DELAY_SECONDS)
                continue  # Go to the next attempt
            else:
                # If retries are exhausted, re-raise the error to be caught by the main view
                raise

        except IntegrityError:
            # Catch permanent errors like unique constraint violation (UID exists)
            # This is not retry-worthy, so we re-raise it immediately
            raise

    # This line ensures we raise an exception if the loop somehow exits without returning successfully
    raise Exception("Exited profile creation retry loop unexpectedly.")


class CreateProfileView(APIView):
    """
    Endpoint for a newly created Firebase user to link their Firebase UID
    to a new GymUser profile in the Django database, with robust error handling.
    """
    # Optional overrides defaults, if you want to keep endpoints open this endpoint is open
    authentication_classes = [FirebaseAuthentication]  # []
    permission_classes = [IsFirebaseAuthenticated]  # -- Only for this route --# # [AllowAny] or [IsAuthenticated]

    def post(self, request):
        user = request.user  # Gym user object
        # 1. Check if the profile is already linked (in case the client retries the whole flow)
        # if user.is_authenticated and hasattr(user, "firebase_uid") and user.firebase_uid:
        #     serializer = UserProfileSerializer(user)
        #     return Response(
        #         {"detail": "Profile already linked.", "profile": serializer.data},
        #         status=status.HTTP_200_OK
        #     )
        # Cleaner
        if isinstance(user, GymUser):
            serializer = UserProfileSerializer(user)
            return Response(
                {"detail": "Profile already linked.", "profile": serializer.data},
                status=status.HTTP_200_OK
            )

        # Get data from the verified token attached to the request by FirebaseAuthentication
        # Trusted identity
        firebase_uid = request.auth.get('uid')
        email = request.auth.get('email')

        provider = request.auth.get('firebase', {}).get('sign_in_provider')

        # Client-provided profile data
        username = request.data.get('username')
        first_name = request.data.get('first_name')
        last_name = request.data.get('last_name')

        # 2. Execute Profile Creation with Server-Side Retry
        try:
            user_instance, is_newly_created = create_profile_with_retry(firebase_uid=firebase_uid,
                                                                        email=email,
                                                                        first_name=first_name,
                                                                        last_name=last_name)

            serializer = UserProfileSerializer(user_instance)

            if is_newly_created:
                return Response(
                    {"detail": "User profile created and linked successfully.", "profile": serializer.data},
                    status=status.HTTP_201_CREATED
                )
            else:
                # If the retry logic found an existing user, return 200 OK
                return Response(
                    {"detail": "Profile exists.", "profile": serializer.data},
                    status=status.HTTP_200_OK
                )

        except IntegrityError as e:
            # Catches permanent unique constraint violation (e.g., email or UID already exists)
            print(f"Database Integrity Error: {e}")
            return Response(
                {
                    "detail": "Profile creation failed due to database conflict (UID or email exists). This is a permanent error."},
                status=status.HTTP_409_CONFLICT
            )

        except Exception as e:
            # Catches OperationalError after retries, or any other critical failure
            print(f"CRITICAL SERVER ERROR during profile creation: {str(e)}")
            return Response(
                {
                    "detail": "A critical server error occurred. The database could not be reached after multiple attempts."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )


class CurrentUserView(APIView):
    """
    Endpoint to fetch the currently authenticated user's profile details.
    Requires a valid Firebase ID Token in the Authorization header.
    Path: /api/v1/users/profiles/me/
    """
    authentication_classes = [FirebaseAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        The FirebaseAuthentication class has already verified the token
        and set request.user to the corresponding GymUser object.
        """
        # request.user contains the authenticated GymUser instance
        user = request.user

        # Serialize the user data using the existing serializer
        serializer = UserProfileSerializer(user)

        # Return the data with a 200 OK status
        return Response(serializer.data, status=status.HTTP_200_OK)
