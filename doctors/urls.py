# doctors/urls.py (FINAL UPDATED CODE - Confirmed)

from django.urls import path, re_path 
from django.contrib.auth.decorators import login_required
from . import views

urlpatterns = [
    # 1. Doctor Profile Edit (Dashboard link)
    path('profile/edit/', login_required(views.DoctorProfileUpdateView.as_view()), name='doctor_profile_edit'),
    
    # 2. View Doctor Schedule - UPDATED to accept an optional date
    re_path(r'^schedule/(?:(?P<date>\d{4}-\d{2}-\d{2})/)?$', 
            login_required(views.DoctorScheduleView.as_view()), 
            name='doctor_schedule'),
    
    # 3. View List of Assigned Patients
    path('patients/', login_required(views.PatientListView.as_view()), name='patient_list'),
    
    # 4. E-Prescribe Form (Issue New Prescription)
    path('prescribe/', login_required(views.PrescriptionCreateView.as_view()), name='e_prescribe_form'),

    # 5. Prescription List View
    path('prescriptions/', login_required(views.PrescriptionListView.as_view()), name='prescription_list'),

    # 6. Prescription Detail View 
    path('prescription/<int:pk>/', views.PrescriptionDetailView.as_view(), name='prescription_detail'),
    
    # 7. EXPORT SCHEDULE VIEW
    re_path(r'^schedule/export/(?:(?P<date>\d{4}-\d{2}-\d{2})/)?$', 
            login_required(views.ExportScheduleView.as_view()), 
            name='doctor_schedule_export'),

    # 8. Doctor Public Profile View
    path('<str:username>/', views.DoctorDetailView.as_view(), name='doctor_public_profile'),
]