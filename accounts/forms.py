# accounts/forms.py

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User

class CustomUserCreationForm(UserCreationForm):
    """
    A custom form for creating a user. It includes the role selection field.
    """
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'role') # Include 'role' in registration form
        
class CustomAuthenticationForm(AuthenticationForm):
    """
    Standard authentication form using the custom user model.
    """
    pass