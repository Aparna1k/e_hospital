from django.urls import path
from django.contrib.auth.decorators import login_required
from django.views.generic import TemplateView
from . import views
# CORRECT: Import the function-based view 'patient_dashboard'
from core.views import patient_dashboard 


# NOTE: The root path for these URLs is 'patients/' (from e_hospitality/urls.py)
urlpatterns = [
    # --- SPECIFIC PATHS (MUST COME FIRST) ---
    
    # 1. Patient Dashboard URL 
    # NOTE: This path should ideally be in core/urls.py if it handles the core dashboard.
    path('dashboard/', patient_dashboard, name='dashboard_patient'),
    
    # 2. Patient Profile Edit 
    path('profile/edit/', login_required(views.PatientProfileUpdateView.as_view()), name='patient_profile_edit'),
    
    # 3. Patient's OWN Medical History View (no PK needed)
    path('medical-history/', login_required(views.MedicalHistoryView.as_view()), name='medical_history'),
    
    # 4. Patient's OWN Prescription History View
    path('my-prescriptions/', login_required(views.PatientPrescriptionHistoryView.as_view()), name='patient_prescription_history'),

    # 5. Educational Resources (Using a direct TemplateView to save a view definition)
    path('educational-resources/', 
             login_required(TemplateView.as_view(template_name='patients/health_resource.html')), 
             name='health_resource'),
             
    # 6. Doctor/Admin View of Specific Patient's Record (NEW - uses PK)
    # This must come before the generic public profile path.
    path('<int:pk>/record/', login_required(views.PatientRecordDetailView.as_view()), name='doctor_view_patient_record'), 

    # --- GENERIC PATH (MUST COME LAST) ---
    
    # 7. Patient Public Profile (Catch-all for usernames/slugs)
    path('<str:username>/', views.PatientDetailView.as_view(), name='patient_public_profile'),
]
