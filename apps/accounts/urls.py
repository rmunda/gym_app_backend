from django.urls import path
# We now import views from the new 'api' package
from .api.api_views import CreateProfileView, CurrentUserView

urlpatterns = [
    # 1. Endpoint for new Firebase users to establish their Django profile
    path('profiles/create/', CreateProfileView.as_view(), name='create_profile'),

    # 2. Endpoint to retrieve the current authenticated user's profile
    path('profiles/me/', CurrentUserView.as_view(), name='current_user_profile'),
]
