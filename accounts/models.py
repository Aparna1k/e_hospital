# accounts/models.py

from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """
    Custom User Model inheriting from AbstractUser, adding the role field.
    """
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrator'
        DOCTOR = 'DOCTOR', 'Doctor'
        PATIENT = 'PATIENT', 'Patient'

    # Set the default role to PATIENT for new registrations
    role = models.CharField(max_length=50, choices=Role.choices, default=Role.PATIENT)
    
    def get_dashboard_url(self):
        """Returns the appropriate dashboard URL based on the user's role."""
        if self.role == self.Role.ADMIN:
            return '/dashboard/admin/'
        elif self.role == self.Role.DOCTOR:
            return '/dashboard/doctor/'
        elif self.role == self.Role.PATIENT:
            return '/dashboard/patient/'
        return '/'

    def __str__(self):
        return self.username