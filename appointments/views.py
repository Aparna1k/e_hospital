from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.decorators import action
from rest_framework.response import Response
from django.views.generic import ListView, DetailView
from django.views.generic.edit import CreateView
from django.contrib.auth.mixins import LoginRequiredMixin 
from django.urls import reverse_lazy, reverse 
from django.http import HttpResponseForbidden, HttpResponseRedirect 

from .models import Appointment
from .serializers import AppointmentSerializer
from .forms import AppointmentBookingForm 
from accounts.models import User
from patients.models import PatientProfile # <-- PatientProfile.DoesNotExist is required
from core.permissions import IsDoctorOrAdmin

# =============================================================
# --- 1. DRF API VIEWS (Handles JSON/Data Operations) ---
# =============================================================
# (AppointmentViewSet remains unchanged)

class AppointmentViewSet(viewsets.ModelViewSet):
    """
    API for managing appointments.
    - Patient: Create, List own, Cancel own.
    - Doctor: List own, Update status (Confirm, Complete, Cancel).
    - Admin: Full CRUD.
    """
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.PATIENT:
            try:
                patient_profile = user.patient_profile
                return Appointment.objects.filter(patient=patient_profile).order_by('start_time')
            except PatientProfile.DoesNotExist:
                return Appointment.objects.none()
        elif user.role == User.Role.DOCTOR:
            try:
                doctor_profile = user.doctor_profile
                return Appointment.objects.filter(doctor=doctor_profile).order_by('start_time')
            except Exception:
                return Appointment.objects.none()
        # Admin sees all appointments
        return Appointment.objects.all().order_by('start_time')

    def perform_create(self, serializer):
        user = self.request.user
        if user.role != User.Role.PATIENT:
            raise PermissionDenied("Only patients can create new appointments.")
            
        try:
            patient_profile = user.patient_profile
        except PatientProfile.DoesNotExist:
            raise ValidationError("Patient profile not found.")
            
        serializer.save(patient=patient_profile, status=Appointment.AppointmentStatus.SCHEDULED)

    def perform_update(self, serializer):
        user = self.request.user
        instance = serializer.instance
        
        if user.role not in [User.Role.DOCTOR, User.Role.ADMIN]:
            raise PermissionDenied("You do not have permission to update appointments.")

        if user.role == User.Role.DOCTOR and instance.doctor.user != user:
            raise PermissionDenied("You can only update appointments assigned to you.")
        
        serializer.save()

    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        user = request.user
        
        is_owner = appointment.patient.user == user
        is_doctor_assigned = appointment.doctor.user == user
        is_admin = user.role == User.Role.ADMIN
        
        if not (is_owner or (is_doctor_assigned and user.role == User.Role.DOCTOR) or is_admin):
            raise PermissionDenied("You do not have permission to cancel this appointment.")

        if appointment.status in [Appointment.AppointmentStatus.COMPLETED, Appointment.AppointmentStatus.CANCELED]:
            raise ValidationError("Appointment is already completed or canceled.")

        appointment.status = Appointment.AppointmentStatus.CANCELED
        appointment.save()
        
        return Response({'status': 'Appointment canceled'}, status=200)

    @action(detail=True, methods=['patch'], permission_classes=[IsDoctorOrAdmin])
    def complete(self, request, pk=None):
        appointment = self.get_object()
        user = request.user

        if user.role == User.Role.DOCTOR and appointment.doctor.user != user:
            raise PermissionDenied("You can only complete your own appointments.")

        if appointment.status in [Appointment.AppointmentStatus.COMPLETED, Appointment.AppointmentStatus.CANCELED]:
            raise ValidationError(f"Cannot complete appointment with status: {appointment.status}")

        appointment.status = Appointment.AppointmentStatus.COMPLETED
        appointment.save()
        
        return Response({'status': 'Appointment marked as completed'}, status=200)

# =============================================================
# --- 2. TEMPLATE VIEWS (For HTML Rendering) ---
# =============================================================

class AppointmentListView(LoginRequiredMixin, ListView):
    """
    View to display a list of relevant appointments.
    """
    model = Appointment
    template_name = 'appointments/appointment_list.html'
    context_object_name = 'appointments'

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.PATIENT:
            try:
                # Use related name for direct access, which is safer and cleaner
                patient_profile = user.patient_profile
                return Appointment.objects.filter(patient=patient_profile).order_by('-start_time')
            except PatientProfile.DoesNotExist:
                return Appointment.objects.none()
        elif user.role == User.Role.DOCTOR:
            try:
                doctor_profile = user.doctor_profile 
                return Appointment.objects.filter(doctor=doctor_profile).order_by('-start_time')
            except Exception:
                return Appointment.objects.none()
        # Admin
        return Appointment.objects.all().order_by('-start_time')

class AppointmentBookingView(LoginRequiredMixin, CreateView):
    """
    View to handle the form for a patient to book a new appointment.
    """
    model = Appointment
    form_class = AppointmentBookingForm
    template_name = 'appointments/appointment_booking_form.html'
    success_url = reverse_lazy('appointment_list')

    def dispatch(self, request, *args, **kwargs):
        # Only allow patients to access the booking form
        if request.user.role != User.Role.PATIENT:
            return HttpResponseForbidden("Only patients are authorized to book new appointments.")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        # --- FIX APPLIED HERE (Ensures patient profile exists) ---
        try:
            # Attempts to get the PatientProfile object related to the current User
            patient_profile = self.request.user.patient_profile
        except PatientProfile.DoesNotExist:
            # If the profile doesn't exist, redirect to the profile creation/edit page
            # Assuming 'patient_profile_edit' is the URL name for updating the patient profile
            return HttpResponseRedirect(reverse('patient_profile_edit'))
        except Exception:
            # Catch all other exceptions (like if the related_name is wrong)
            return HttpResponseForbidden("System Error: Patient profile configuration is invalid.")
        
        # Set the patient and default status before saving
        form.instance.patient = patient_profile
        form.instance.status = Appointment.AppointmentStatus.SCHEDULED
        
        return super().form_valid(form)

class AppointmentDetailView(LoginRequiredMixin, DetailView):
    """
    View to display the details of a single appointment.
    """
    model = Appointment
    template_name = 'appointments/appointment_list.html'
    context_object_name = 'appointment'
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role == User.Role.PATIENT:
            return queryset.filter(patient__user=user)
        elif user.role == User.Role.DOCTOR:
            return queryset.filter(doctor__user=user)
        return queryset
