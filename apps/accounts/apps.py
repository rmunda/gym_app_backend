from django.apps import AppConfig
import firebase_admin
from firebase_admin import credentials
from django.conf import settings
import os

class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.accounts'

    def ready(self):
        # Prevent double initialization
        if not firebase_admin._apps:
            cred = credentials.Certificate(
                os.path.join(settings.BASE_DIR, 'config/firebase_service_account.json')
            )
            firebase_admin.initialize_app(cred)
