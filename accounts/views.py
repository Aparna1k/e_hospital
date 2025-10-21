# accounts/views.py

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib import messages
from django.views.generic import View
from django.contrib.auth.views import LoginView
from .forms import CustomUserCreationForm, CustomAuthenticationForm

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import UserRegistrationSerializer

# --- Template Views (Render HTML Pages) ---

class CustomLoginView(LoginView):
    """Handles session-based login and directs to the appropriate dashboard."""
    template_name = 'accounts/login.html'
    authentication_form = CustomAuthenticationForm

    def get_success_url(self):
        # Uses the custom method on the User model
        return self.request.user.get_dashboard_url()

def register_view(request):
    """Handles session-based registration with role selection."""
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Log in user immediately after registration
            login(request, user)
            messages.success(request, 'Registration successful. Welcome to E-Hospitality!')
            return redirect(user.get_dashboard_url())
        else:
            messages.error(request, 'Registration failed. Please check the form.')
    else:
        form = CustomUserCreationForm()
    
    # Apply Bootstrap styling to the form fields for consistent look
    for field in form:
        if field.field.widget.__class__.__name__ in ['TextInput', 'PasswordInput', 'EmailInput', 'Select']:
            field.field.widget.attrs.update({'class': 'form-control'})
            
    return render(request, 'accounts/register.html', {'form': form})

def custom_logout_view(request):
    """Handles session logout and redirects to the landing page."""
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('landing')

# --- API View (For external or AJAX/Fetch registration) ---

class RegisterAPIView(APIView):
    """Handles JWT-based registration via a POST request."""
    permission_classes = [] # Allow unauthenticated users to register

    def post(self, request, *args, **kwargs):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({"message": "User registered successfully.", "user_id": user.id}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)