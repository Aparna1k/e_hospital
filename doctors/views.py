from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

import datetime
import csv
from django.views.generic import TemplateView, ListView, DetailView, View
from django.views.generic.edit import UpdateView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy, reverse
from django.http import Http404, HttpResponse
from django.db.models import Max, Q
from django.shortcuts import redirect
from django.utils import timezone # <--- ADDED THIS IMPORT

# =============================================================
# --- ASSUMED MODEL IMPORTS ---
# It's crucial these models exist and are correctly named.
# We use a placeholder Try/Except block for robustness in a snippet context.
try:
    from appointments.models import Appointment
    from patients.models import PatientProfile
except ImportError as e:
    # In a real project, this print statement helps debugging during setup
    print(f"Warning: Could not import Appointment/PatientProfile models: {e}")
    class Appointment: objects=None;
    class PatientProfile: objects=None;
# =============================================================

from .models import DoctorProfile, EPrescription
from .forms import DoctorProfileForm, EPrescriptionForm
from .serializers import DoctorProfileSerializer, EPrescriptionSerializer
from accounts.models import User
from core.permissions import IsDoctor

# =============================================================
# --- Helper function to safely get the doctor's profile ---
# =============================================================
def get_doctor_profile(user):
    """Retrieves the DoctorProfile for the given User object."""
    # Check for the correct role first for efficiency
    if user.is_authenticated and user.role == User.Role.DOCTOR:
        try:
            # Accessing the related object via the reverse foreign key relationship
            return user.doctor_profile
        except DoctorProfile.DoesNotExist:
            # If the profile doesn't exist, return None
            return None
    return None

# =============================================================
# --- 1. DRF API VIEWS ---
# =============================================================

class DoctorProfileViewSet(viewsets.ModelViewSet):
    """API endpoint that allows doctors to view/edit their own profile."""
    serializer_class = DoctorProfileSerializer
    permission_classes = [IsAuthenticated, IsDoctor] # Ensure only authenticated doctors can access generally

    def get_queryset(self):
        """Filters the queryset to only include the requesting user's profile."""
        user = self.request.user
        if user.role == User.Role.DOCTOR:
            # Only allow the doctor to see their own profile
            return DoctorProfile.objects.filter(user=user)
        # Admins can see all, but for security, typically we restrict this further in production.
        return DoctorProfile.objects.all()

    def perform_create(self, serializer):
        # Prevent creation via API; profiles should be created upon user registration
        raise PermissionDenied("Doctor profiles are automatically managed via user registration.")

    def perform_update(self, serializer):
        """Ensures a user can only update their own profile, or an admin can update any."""
        user = self.request.user
        profile_user = serializer.instance.user
        if profile_user == user or user.role == User.Role.ADMIN:
            serializer.save()
        else:
            raise PermissionDenied("You do not have permission to update this profile.")

    def perform_destroy(self, instance):
        """Prevents deletion except by an administrator."""
        if self.request.user.role != User.Role.ADMIN:
            raise PermissionDenied("Only administrators can delete doctor profiles.")
        instance.delete()


class EPrescriptionViewSet(viewsets.ModelViewSet):
    """API endpoint for creating, viewing, and managing prescriptions."""
    serializer_class = EPrescriptionSerializer
    # Explicitly enforce IsDoctor permission for clear API access control
    permission_classes = [IsAuthenticated, IsDoctor]

    def get_queryset(self):
        """Filters prescriptions to only those created by the requesting doctor."""
        user = self.request.user
        doctor_profile = get_doctor_profile(user)

        if doctor_profile:
            # Filter using doctor_id (PK) for the most direct and efficient query
            return EPrescription.objects.filter(doctor_id=doctor_profile.pk).order_by('-date_prescribed')

        # If the user is not a doctor (IsDoctor permission should handle this, but defensive coding)
        return EPrescription.objects.none()

    def perform_create(self, serializer):
        """Automatically assigns the current doctor to the prescription."""
        user = self.request.user
        doctor_profile = get_doctor_profile(user)
        if doctor_profile:
            serializer.save(doctor=doctor_profile)
        else:
            # This should technically be caught by IsDoctor permission, but is a safe fallback
            raise PermissionDenied("Only doctors can create prescriptions.")

    def perform_update(self, serializer):
        """Ensures a doctor can only modify prescriptions they wrote."""
        user = self.request.user
        doctor_profile = get_doctor_profile(user)

        # Check if the current user is the doctor who wrote it, or an admin
        if serializer.instance.doctor == doctor_profile or user.role == User.Role.ADMIN:
            serializer.save()
        else:
            raise PermissionDenied("You do not have permission to modify this prescription.")

# =============================================================
# --- 2. TEMPLATE VIEWS (General Doctor Dashboard and List Views) ---
# =============================================================

class DoctorDashboardView(LoginRequiredMixin, TemplateView):
    """Displays the doctor's dashboard with dynamic counts and next appointment."""
    template_name = 'doctors/dashboard_doctor.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor_user = self.request.user
        doctor_profile = get_doctor_profile(doctor_user)
        today = datetime.date.today()

        if doctor_profile:
            # 1. All Appointments scheduled for TODAY (for the count display)
            all_today_appointments = Appointment.objects.filter(
                doctor=doctor_profile,
                start_time__date=today
            ).select_related('patient__user').order_by('start_time')

            # 2. Total Active Patients: Count of distinct patients who have ever seen this doctor.
            active_patients = PatientProfile.objects.filter(
                appointments__doctor=doctor_profile
            ).distinct()

            # 3. Next UPCOMING Appointment: Filter all_today_appointments to only those that haven't started yet.
            now = timezone.now()
            first_upcoming_appointment = all_today_appointments.filter(
                start_time__gte=now # Key fix: filter appointments whose start time is greater than or equal to now.
            ).first()

            context.update({
                'patients_scheduled_today_count': all_today_appointments.count(), # Count is total for the day
                'total_active_patients_count': active_patients.count(),
                'first_appointment': first_upcoming_appointment, # This is the next one up
                # Placeholder for records that need signing (replace with actual logic if available)
                'records_to_sign_count': 3,
            })
        else:
            # Handle case where doctor profile is missing
            context.update({
               'patients_scheduled_today_count': 0,
               'total_active_patients_count': 0,
               'first_appointment': None,
               'records_to_sign_count': 0,
             })

        return context


class DoctorScheduleView(LoginRequiredMixin, TemplateView):
    """View to display the doctor's appointment schedule for a specific date."""
    template_name = 'doctors/doctor_schedule.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor_profile = get_doctor_profile(self.request.user)

        # 1. Get Date from URL or default to today
        date_str = self.kwargs.get('date')
        target_date = datetime.date.today()
        if date_str:
            try:
                target_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                # Fallback to today if URL date is invalid
                pass

        # 2. Calculate previous and next dates for navigation links
        prev_date = target_date - datetime.timedelta(days=1)
        next_date = target_date + datetime.timedelta(days=1)

        context['target_date'] = target_date
        context['prev_date_str'] = prev_date.strftime('%Y-%m-%d')
        context['next_date_str'] = next_date.strftime('%Y-%m-%d')

        # 3. Query appointments
        if doctor_profile:
            appointments = Appointment.objects.filter(
                doctor=doctor_profile,
                start_time__date=target_date
            ).select_related('patient', 'patient__user').order_by('start_time')
        else:
            appointments = Appointment.objects.none()

        context['appointments'] = appointments

        return context


class ExportScheduleView(LoginRequiredMixin, View):
    """View to export the doctor's schedule as a CSV file."""

    def get(self, request, date=None):
        doctor_user = request.user
        doctor_profile = get_doctor_profile(doctor_user)

        if not doctor_profile:
            return redirect('doctor_dashboard') # Redirect if not a valid doctor

        # Date handling logic (similar to DoctorScheduleView)
        target_date = datetime.date.today()
        if date:
            try:
                target_date = datetime.datetime.strptime(date, '%Y-%m-%d').date()
            except ValueError:
                pass

        # Fetch appointments for the target date
        appointments = Appointment.objects.filter(
            doctor=doctor_profile,
            start_time__date=target_date
        ).select_related('patient__user').order_by('start_time')

        # CSV generation setup
        response = HttpResponse(content_type='text/csv')
        filename = f'schedule_doctor_{doctor_user.username}_{target_date.strftime("%Y%m%d")}.csv'
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        writer.writerow(['Time', 'Patient Name', 'Patient ID', 'Reason', 'Status'])

        for appt in appointments:
            patient_name = appt.patient.user.get_full_name() or appt.patient.user.username
            writer.writerow([
                appt.start_time.strftime('%H:%M %p'),
                patient_name,
                appt.patient.pk,
                appt.reason,
                appt.status
            ])

        return response


class PatientListView(LoginRequiredMixin, ListView):
    """View to display the doctor's list of assigned patients."""
    model = PatientProfile
    template_name = 'doctors/patient_list.html'
    context_object_name = 'patients'

    def get_queryset(self):
        """Annotates patients with their last visit date."""
        user = self.request.user
        doctor_profile = get_doctor_profile(user)

        if not doctor_profile:
            return PatientProfile.objects.none()

        # Get all patients who have ever had an appointment with this doctor
        # Annotate each patient with the Max (latest) start_time from their appointments with the doctor
        queryset = PatientProfile.objects.filter(
            appointments__doctor=doctor_profile
        ).annotate(
            last_visit=Max('appointments__start_time')
        ).distinct().select_related('user').order_by('user__last_name')

        return queryset


# =============================================================
# --- 3. PRESCRIPTION VIEWS ---
# =============================================================

class PrescriptionCreateView(LoginRequiredMixin, CreateView):
    """Handles displaying and creating a new EPrescription record."""
    model = EPrescription
    form_class = EPrescriptionForm
    template_name = 'doctors/e_prescribe_form.html'
    success_url = reverse_lazy('prescription_list')

    def get_initial(self):
        """Pre-populates the patient field if patient_id is passed via GET parameter."""
        initial = super().get_initial()
        patient_id = self.request.GET.get('patient_id')
        if patient_id:
            try:
                # Fetch the patient to ensure it exists
                patient_profile = PatientProfile.objects.get(pk=patient_id)
                initial['patient'] = patient_profile.pk
            except PatientProfile.DoesNotExist:
                pass
        return initial

    def form_valid(self, form):
        """Saves the prescription, assigning the current doctor automatically."""
        user = self.request.user
        doctor_profile = get_doctor_profile(user)

        if not doctor_profile:
            raise PermissionDenied("Only doctors with a complete profile can create prescriptions.")

        form.instance.doctor = doctor_profile
        return super().form_valid(form)


class PrescriptionDetailView(LoginRequiredMixin, DetailView):
    """Displays the detail of a specific prescription."""
    model = EPrescription
    template_name = 'doctors/prescription_detail.html'
    context_object_name = 'prescription'

    def get_queryset(self):
        """Ensures a user can only see prescriptions relevant to them (as doctor or patient)."""
        qs = super().get_queryset()
        user = self.request.user
        doctor_profile = get_doctor_profile(user)

        if user.role == User.Role.PATIENT:
            # Patient can only see prescriptions written for them
            try:
                patient_profile = user.patient_profile # Assuming reverse relation exists
                return qs.filter(patient=patient_profile)
            except PatientProfile.DoesNotExist:
                return qs.none() # Or handle if patient profile is missing
        elif doctor_profile:
            # Doctor can only see prescriptions they wrote
            # Filter using the doctor_id (PK)
            return qs.filter(doctor_id=doctor_profile.pk)

        # Admin or unauthorized user will see none (or rely on system-wide permission checks)
        return qs.none()

class PrescriptionListView(LoginRequiredMixin, ListView):
    """Lists all prescriptions written by the logged-in doctor."""
    model = EPrescription
    template_name = 'doctors/prescription_list.html'
    context_object_name = 'prescriptions'

    def get_queryset(self):
        """Filters prescriptions by the current doctor's profile."""
        user = self.request.user
        doctor_profile = get_doctor_profile(user)

        if doctor_profile:
            # Filter by the doctor's primary key (pk)
            return EPrescription.objects.filter(doctor_id=doctor_profile.pk).order_by('-date_prescribed')
        return EPrescription.objects.none()


# =============================================================
# --- 4. PROFILE VIEWS ---
# =============================================================

class DoctorDetailView(DetailView):
    """Public view of a doctor's profile, accessible by username slug."""
    model = DoctorProfile
    slug_field = 'user__username'
    slug_url_kwarg = 'username'
    template_name = 'doctors/public_profile.html'
    context_object_name = 'doctor_profile'

class DoctorProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Private view for the doctor to update their own profile details."""
    model = DoctorProfile
    form_class = DoctorProfileForm
    template_name = 'doctors/profile_edit.html'

    def get_object(self, queryset=None):
        """Ensures the user can only edit their own profile."""
        try:
            return self.request.user.doctor_profile
        except DoctorProfile.DoesNotExist:
            raise Http404("Doctor profile not found.")

    def get_success_url(self):
        return reverse('doctor_dashboard')
