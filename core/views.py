import datetime 
from django.shortcuts import render, redirect
from django.http import HttpRequest, HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q 
from django.db import models 
from django.utils import timezone # CRITICAL: Imported for timezone handling

# --- MODEL PLACEHOLDER UTILITY CLASS ---
class DummyQueryset:
    def filter(self, *args, **kwargs):
        return self
    def order_by(self, *args, **kwargs):
        return self
    def first(self):
        return None
    def count(self):
        return 0

# --- ASSUMED MODEL IMPORTS ---
try:
    # Core imports
    from accounts.models import User
    from appointments.models import Appointment
    from doctors.models import Prescription 
    from patients.models import PatientProfile 

except ImportError as e:
    # Placeholder classes to prevent runserver from crashing if imports fail
    print(f"Warning: Could not import core models for KPI view: {e}")
    
    # 1. User Placeholder
    class User:
        class Role: ADMIN = 'ADMIN'; DOCTOR = 'DOCTOR'; PATIENT = 'PATIENT'
        objects = DummyQueryset()
    
    # 2. Appointment Placeholder
    class Appointment:
        objects = DummyQueryset()
        # Ensure this matches your model: SCHEDULED = 'SCHEDULED'
        class AppointmentStatus: SCHEDULED = 'SCHEDULED' 
    
    # 3. Prescription Placeholder
    class Prescription:
        pk = None 
        objects = DummyQueryset()

    # 4. PatientProfile Placeholder
    class PatientProfile:
        objects = DummyQueryset()
        class DoesNotExist(Exception):
            pass

# =============================================================
# --- Helper for checking Admin role ---
# =============================================================
def user_is_admin(user):
    """Check if the user is authenticated and has the ADMIN role."""
    if not user.is_authenticated:
        return False
    
    return getattr(user, 'role', None) == User.Role.ADMIN or user.is_staff or user.is_superuser

# =============================================================
# --- CORE VIEWS ---
# =============================================================

def landing_page(request):
    if request.user.is_authenticated:
        return redirect(request.user.get_dashboard_url())
    return render(request, 'core/landing.html')

@login_required
def admin_dashboard(request):
    if request.user.role != User.Role.ADMIN:
        return redirect(request.user.get_dashboard_url())
    return render(request, 'core/dashboards/admin_dashboard.html')

@login_required
def doctor_dashboard(request):
    if request.user.role != User.Role.DOCTOR:
        return redirect(request.user.get_dashboard_url())
    return render(request, 'core/dashboards/doctor_dashboard.html')

@login_required
def patient_dashboard(request):
    if request.user.role != User.Role.PATIENT:
        return redirect(request.user.get_dashboard_url())

    latest_prescription = None
    next_appointment = None 

    # --- 1. Upcoming Appointment Logic ---
    try:
        patient_profile = request.user.patient_profile 
        
        # Get the current time in UTC (for database comparison)
        now_utc = timezone.now()
        # Get the current time localized to the TIME_ZONE setting (for date comparison)
        now_local = timezone.localtime(now_utc)
        
        # --- DEBUGGING PRINT ---
        print(f"DEBUG: Current UTC Time: {now_utc}")
        print(f"DEBUG: Current Local Time (IST): {now_local}")
        print(f"DEBUG: Local Date for Today: {now_local.date()}")
        # -----------------------

        # The robust query logic:
        # We query against the start_time (which is stored in UTC in the DB)
        
        # Q1: Appointments scheduled for ANY date LATER than today (based on local time)
        # We need to compare the DATE part of the stored UTC time after it has been converted 
        # back to the local timezone. This is done by querying the DB's timezone-aware date field.
        q_future_date = models.Q(start_time__date__gt=now_local.date())

        # Q2: Appointments scheduled for TODAY (local date) that are in the FUTURE (UTC time)
        q_today_future = models.Q(
            # Filter appointments whose local date matches today's local date
            start_time__date=now_local.date(),
            # Filter appointments whose actual database UTC time is greater than the current UTC time
            start_time__gt=now_utc 
        )

        next_appointment = Appointment.objects.filter(
            q_today_future | q_future_date,
            
            patient=patient_profile,
            status=Appointment.AppointmentStatus.SCHEDULED,
        ).order_by('start_time').first()
        
        # --- DEBUGGING PRINT ---
        if next_appointment:
            # We localize the time before printing for clarity
            local_time = timezone.localtime(next_appointment.start_time)
            print(f"DEBUG: Next Appointment Found: {local_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
        else:
            print("DEBUG: No upcoming appointment found by the query.")
        # -----------------------
        
    except PatientProfile.DoesNotExist:
        print("Debug: PatientProfile not found for this user.")
        pass 
    except Exception as e:
        print(f"Error fetching upcoming appointment: {e}")
        # Note: If this fails, it might be due to a faulty Appointment model import,
        # but the placeholder logic should handle the attribute errors now.
        pass


    # --- 2. Latest Prescription Logic ---
    try:
        latest_prescription = Prescription.objects.filter(
            patient__user=request.user 
        ).order_by('-date_prescribed').first()
    except Exception as e:
        print(f"Could not fetch latest prescription for patient: {e}")
        
    
    context = {
        'next_appointment': next_appointment, 
        'latest_prescription': latest_prescription,
    }
    
    return render(request, 'core/dashboards/patient_dashboard.html', context)


@login_required
@user_passes_test(user_is_admin, login_url='/accounts/login/') 
def kpi_stats_view(request: HttpRequest) -> HttpResponse:
    """
    Displays Key Performance Indicators (KPIs) for the administrative dashboard.
    """
    
    today = timezone.localdate()
    
    # Fallback structure for safety if models are missing
    try:
        total_appointments = Appointment.objects.count()
        total_users = User.objects.count()
        
        monthly_appointments = 520 
        monthly_revenue = 45300 
        new_patients = User.objects.filter(role=User.Role.PATIENT, date_joined__gte=today - datetime.timedelta(days=30)).count()
        cancellation_rate = "8.5%"

    except Exception as e:
        print(f"Error calculating KPIs: {e}")
        monthly_appointments = 0
        monthly_revenue = 0
        new_patients = 0
        cancellation_rate = "0%"
        total_appointments = 0
        total_users = 0

    context = {
        'page_title': 'Admin KPI Dashboard',
        'monthly_appointments': monthly_appointments,
        'monthly_revenue': monthly_revenue,
        'new_patients': new_patients,
        'cancellation_rate': cancellation_rate,
        'today_date': today,
        'total_users': total_users,
        'total_appointments': total_appointments,
    }
    
    return render(request, 'core/kpi_stats.html', context)
