# core/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Landing Page
    path('', views.landing_page, name='landing'),

    # Role-based Dashboards (Require login)
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/doctor/', views.doctor_dashboard, name='doctor_dashboard'),
    path('dashboard/patient/', views.patient_dashboard, name='patient_dashboard'),
    
    # Admin Views
    path('dashboard/admin/kpis/', views.kpi_stats_view, name='kpi_stats'),
]