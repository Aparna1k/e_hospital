# core/permissions.py

from rest_framework import permissions
from accounts.models import User

class IsAdmin(permissions.BasePermission):
    """Allows access only to admin users."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.ADMIN)

class IsDoctor(permissions.BasePermission):
    """Allows access only to doctor users."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.DOCTOR)
        
class IsPatient(permissions.BasePermission):
    """Allows access only to patient users."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.PATIENT)

class IsPatientOrDoctorOrAdmin(permissions.BasePermission):
    """Allows access to any authenticated role."""
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and 
                    user.role in [User.Role.ADMIN, User.Role.DOCTOR, User.Role.PATIENT])

class IsDoctorOrAdmin(permissions.BasePermission):
    """Allows access only to Doctor or Admin roles."""
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and 
                    user.role in [User.Role.ADMIN, User.Role.DOCTOR])