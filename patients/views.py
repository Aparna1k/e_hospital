from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.views.generic import TemplateView, ListView, DetailView
from django.views.generic.edit import UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin 
from django.urls import reverse_lazy 
from django.http import Http404 
from django.utils import timezone
from datetime import timedelta
from django.db import models # <--- CRITICAL: Necessary for models.Q()
from django.shortcuts import get_object_or_404 # Improved import for cleaner object retrieval

# Assuming these models/modules are used
from .models import PatientProfile, MedicalRecord
from .serializers import PatientProfileSerializer, MedicalRecordSerializer
from .forms import PatientProfileForm 
# Assuming accounts app defines the User model
from accounts.models import User
# Assuming core app defines custom permissions
from core.permissions import IsDoctorOrAdmin

# NOTE: Must import Appointment model from its app (e.g., 'appointments')
try:
    from appointments.models import Appointment 
    # Placeholder imports for related functionality needed in the dashboard view
    # Assuming these models exist in other apps for the counts
    from doctors.models import EPrescription # <-- CRITICAL: Imported EPrescription
    from billing.models import Invoice 
except ImportError:
    # If import fails, define a dummy class to handle the error gracefully.
    print("WARNING: Could not import Appointment/EPrescription/Invoice models. FIX THE IMPORT PATH.")
    class Appointment:
        objects=None
    class EPrescription:
        objects=None
    class Invoice:
        objects=None


# =============================================================
# --- 1. DRF API VIEWS (Handles JSON/Data Operations) ---
# =============================================================

class PatientProfileViewSet(viewsets.ModelViewSet):
    """
    API for viewing and managing patient profiles.
    """
    serializer_class = PatientProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.PATIENT:
            return PatientProfile.objects.filter(user=user)
        return PatientProfile.objects.all()

    def perform_create(self, serializer):
        raise PermissionDenied("Patient profiles are automatically managed via user registration.")
        
    def perform_update(self, serializer):
        user = self.request.user
        profile_user = serializer.instance.user

        if profile_user == user or user.role == User.Role.ADMIN:
            serializer.save()
        else:
            raise PermissionDenied("You do not have permission to update this profile.")
            
    def perform_destroy(self, instance):
        if self.request.user.role != User.Role.ADMIN:
            raise PermissionDenied("Only administrators can delete user profiles.")
        instance.delete()


class MedicalRecordViewSet(viewsets.ModelViewSet):
    """
    API for managing medical records.
    """
    serializer_class = MedicalRecordSerializer
    permission_classes = [IsAuthenticated] 

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.PATIENT:
            return MedicalRecord.objects.filter(patient__user=user)
        return MedicalRecord.objects.all()

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsDoctorOrAdmin]
        return super().get_permissions()

    def perform_create(self, serializer):
        # Assuming the doctor is the current user. This requires the User model to have a DoctorProfile relation.
        # For simplicity, we assume doctor field on MedicalRecord links to the User creating it.
        serializer.save(doctor=self.request.user) 

    def perform_update(self, serializer):
        user = self.request.user
        record_doctor = serializer.instance.doctor

        if record_doctor == user or user.role == User.Role.ADMIN:
            serializer.save()
        else:
            raise PermissionDenied("You do not have permission to update this medical record.")

# =============================================================
# --- 2. TEMPLATE VIEWS (For HTML Rendering) ---
# =============================================================

# --- F. Patient Dashboard View (UPDATED for next appointment) ---
class PatientDashboardView(LoginRequiredMixin, TemplateView):
    """
    Displays the patient's main dashboard, including the very next appointment,
    care journey steps, and quick links with dynamic counts.
    """
    template_name = 'core/dashboards/patient_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        patient_profile = None
        
        # Initialize counts
        context['outstanding_bills_count'] = 0
        context['new_prescriptions_count'] = 0
        context['has_booked_appt'] = False
        
        # Check if the Appointment model is functional (not the dummy class)
        if not hasattr(Appointment, 'objects'):
            context['next_appointment'] = None
            return context

        if user.role == User.Role.PATIENT:
            try:
                # 1. Get Patient Profile
                # Use get_object_or_404 to ensure the profile exists before proceeding
                patient_profile = get_object_or_404(PatientProfile, user=user)
                
                now = timezone.now()
                
                # 2. Get Next Upcoming Appointment
                # Logic: (Today AND Time > Now) OR (Any Future Date)
                next_appointment = Appointment.objects.filter(
                    # Q objects FIRST
                    models.Q(start_time__date=now.date(), start_time__gt=now) | 
                    models.Q(start_time__date__gt=now.date()),
                    
                    # KEYWORD ARGUMENTS SECOND
                    patient=patient_profile,
                    status='SCHEDULED', # Ensure status is set to SCHEDULED or PENDING
                ).select_related('doctor__user', 'doctor').order_by('start_time').first()
                
                # 3. Check if the patient has ever booked an appointment (for care journey step)
                context['has_booked_appt'] = next_appointment is not None or \
                                             Appointment.objects.filter(patient=patient_profile).exists()
                
                # 4. Get Dynamic Counts (Assuming EPrescription and Invoice models exist and are functional)
                try:
                    # Count outstanding bills
                    context['outstanding_bills_count'] = Invoice.objects.filter(
                        patient=patient_profile,
                        status__in=['PENDING', 'UNPAID'] # Use appropriate status field/values
                    ).count()
                except AttributeError:
                    print("WARNING: Invoice model or fields not accessible for billing count.")
                    
                try:
                    # Count new/unviewed prescriptions
                    # This relies on the EPrescription model having a boolean field named 'is_viewed'.
                    context['new_prescriptions_count'] = EPrescription.objects.filter(
                        patient=patient_profile,
                        is_viewed=False # Assuming 'is_viewed' field exists on EPrescription
                    ).count()
                except AttributeError:
                    # If EPrescription exists but 'is_viewed' does not, just count all prescriptions
                    if hasattr(EPrescription, 'objects'):
                           context['new_prescriptions_count'] = EPrescription.objects.filter(patient=patient_profile).count()
                    else:
                        print("WARNING: EPrescription model or fields not accessible for prescription count.")


            except Http404:
                # If get_object_or_404 fails, the profile doesn't exist, which leads to a 404 naturally.
                raise Http404("Patient Profile not found for this user.")
            except Exception as e:
                # Catch actual database/query errors
                print(f"Error fetching patient dashboard data: {e}")
                # Log the error but continue to render the dashboard with partial data
                pass

        context['patient_profile'] = patient_profile
        context['next_appointment'] = next_appointment
        return context

# --- G. Patient Prescription History View (NEW) ---
class PatientPrescriptionHistoryView(LoginRequiredMixin, ListView):
    """
    Displays the prescription history ONLY for the logged-in patient.
    Filters EPrescriptions using the patient field.
    """
    # Use the imported EPrescription model
    model = EPrescription 
    template_name = 'patients/prescription_history.html' # <-- New template name
    context_object_name = 'prescriptions'

    def get_queryset(self):
        user = self.request.user
        
        if user.role == User.Role.PATIENT:
            try:
                # CRITICAL: Filter prescriptions where the EPrescription's patient FK links back to the current user's profile
                # patient__user refers to the User linked by the PatientProfile model
                return self.model.objects.filter(patient__user=user).order_by('-date_prescribed')
            except Exception as e:
                # Handle case where patient profile might not exist or database error
                print(f"Error fetching patient prescriptions: {e}")
                return self.model.objects.none()
        
        return self.model.objects.none()


# --- A. Patient Profile Update View ---
class PatientProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = PatientProfile
    form_class = PatientProfileForm
    template_name = 'patients/profile_edit.html'
    success_url = reverse_lazy('dashboard_patient') 

    def get_object(self, queryset=None):
        """Ensures only the logged-in user can update their own profile."""
        if self.request.user.is_authenticated and self.request.user.role == User.Role.PATIENT:
             # Use get_object_or_404 for cleaner lookup and error handling
            return get_object_or_404(PatientProfile, user=self.request.user)
        # If not authenticated or not a patient, raise 404/PermissionDenied
        raise Http404("Patient profile not found or access denied.")


# --- B. Patient Detail/Public Profile View ---
class PatientDetailView(DetailView):
    model = PatientProfile
    slug_field = 'user__username' 
    slug_url_kwarg = 'username' 
    template_name = 'patients/public_profile.html'
    context_object_name = 'patient_profile'
    
# --- C. Medical History View (For Logged-in Patient only) ---
class MedicalHistoryView(LoginRequiredMixin, ListView):
    model = MedicalRecord 
    template_name = 'patients/medical_history.html'
    context_object_name = 'medical_records' 

    def get_queryset(self):
        user = self.request.user
        
        if user.is_authenticated:
            if user.role == User.Role.PATIENT:
                return MedicalRecord.objects.filter(patient__user=user).order_by('-record_date')
            elif user.role in [User.Role.DOCTOR, User.Role.ADMIN]:
                return MedicalRecord.objects.all().order_by('-record_date')
                
        return MedicalRecord.objects.none()

# --- D. Patient Record Detail View (For Doctor to view specific patient) ---
class PatientRecordDetailView(LoginRequiredMixin, DetailView):
    model = PatientProfile
    pk_url_kwarg = 'pk'
    template_name = 'patients/doctor_view_medical_history.html'
    context_object_name = 'target_patient'
    
    def get_queryset(self):
        user = self.request.user
        if user.role in [User.Role.DOCTOR, User.Role.ADMIN]:
            # Doctors/Admins can see all profiles
            return super().get_queryset()
        # Prevent access if not a doctor/admin
        raise PermissionDenied("You do not have permission to view patient records.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        patient_profile = self.object
        # Assuming related_name='medical_records' and 'prescriptions' exists on PatientProfile
        context['medical_records'] = patient_profile.medical_records.all().order_by('-record_date')
        context['prescriptions'] = patient_profile.prescriptions.all().order_by('-date_prescribed')
        return context


# --- E. Educational Resources View ---
class EducationalResourcesView(LoginRequiredMixin, TemplateView):
    template_name = 'patients/health_resource.html'
