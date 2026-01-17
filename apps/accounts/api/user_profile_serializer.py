from rest_framework import serializers
from django.contrib.auth import get_user_model

GymUser = get_user_model()


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for the GymUser model, used to represent the user's profile
    and for returning data after profile creation.
    """

    class Meta:
        model = GymUser
        # Expose only the fields necessary for the client to know their identity and role
        fields = ['id', 'firebase_uid', 'email', 'role', 'first_name', 'last_name']
        read_only_fields = ['id', 'firebase_uid', 'email', 'role', 'first_name', 'last_name']

    # We override create, although it won't be used directly by the client's POST body,
    # the view will handle creation using data from the verified token.
    # We include it here for completeness, though the view bypasses it.
    def create(self, validated_data):
        # This serializer is used primarily for representation,
        # the view handles the creation logic.
        return GymUser.objects.create(**validated_data)
