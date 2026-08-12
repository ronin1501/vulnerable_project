from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    # FLAW 4: Cryptographic Failures (Storing passwords/pins in plaintext)
    # FIX: Use Django's make_password to hash the PIN before storing, or use a proper hashed field.
    # secret_pin = models.CharField(max_length=128) # Comment out plain text field for the fix
    secret_pin = models.CharField(max_length=100)

class Message(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    is_private = models.BooleanField(default=False)
