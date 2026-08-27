import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "studyai.settings")
django.setup()

from django.contrib.auth.models import User
from django.contrib.auth import authenticate

u = User.objects.create_user(username="testuser", password="testpassword123")
print("User created!")

auth_user = authenticate(username="testuser", password="testpassword123")
print("Authenticating with created credentials:", "SUCCESS" if auth_user else "FAILED")

auth_user2 = authenticate(username="testuser ", password="testpassword123")
print("Authenticating with trailing space:", "SUCCESS" if auth_user2 else "FAILED")
