"""
URL configuration for e_hospitality project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# e_hospitality/urls.py

from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)
from rest_framework.routers import DefaultRouter

# --- Static File Imports (ADDED) ---
from django.conf import settings
from django.conf.urls.static import static
# -----------------------------------

# Import all ViewSets
from patients.views import PatientProfileViewSet, MedicalRecordViewSet
from doctors.views import DoctorProfileViewSet, EPrescriptionViewSet
from appointments.views import AppointmentViewSet
from billing.views import InvoiceViewSet, MockPaymentAPIView

# --- DRF Routers (API Endpoints) ---
router = DefaultRouter()
router.register(r'patients/profile', PatientProfileViewSet, basename='patient-profile')
router.register(r'patients/records', MedicalRecordViewSet, basename='medical-record')
router.register(r'doctors/profile', DoctorProfileViewSet, basename='doctor-profile')
router.register(r'doctors/prescriptions', EPrescriptionViewSet, basename='e-prescription')
router.register(r'appointments', AppointmentViewSet, basename='appointment')
router.register(r'billing/invoices', InvoiceViewSet, basename='invoice')

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Core/Landing/Dashboard Views (Template Rendering)
    path('', include('core.urls')),
    
    # Template-based Auth Views (Login, Register, Logout)
    path('', include('accounts.urls')), 
    
    # --- CRITICAL FIX: Add these template URL includes! ---
    path('doctors/', include('doctors.urls')),
    path('patients/', include('patients.urls')),
    path('appointments/', include('appointments.urls')),
    path('billing/', include('billing.urls')),
    # ----------------------------------------------------
    # API Routes
    path('api/', include([
        # JWT Authentication Endpoints
        path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
        path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
        path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
        
        # User/Registration API
        path('accounts/', include('accounts.api_urls')),
        
        # Payment API (Custom Endpoint)
        # Note: Added 'mock_payment' view name for clarity, assuming the template uses it
        path('billing/pay/<int:invoice_id>/', MockPaymentAPIView.as_view(), name='mock_payment'),

        # Router-based APIs (All modules)
        path('', include(router.urls)),
    ])),
]

# ----------------------------------------------------------
# --- STATIC FILES CONFIGURATION (THE FIX FOR 404 ERRORS) ---
# This is required to serve static files (CSS/JS) in development mode.
if settings.DEBUG:
    # This line tells the development server to look in STATICFILES_DIRS 
    # and STATIC_ROOT for static files, resolving the 404s.
    urlpatterns += static('/static/', document_root=settings.STATIC_ROOT)
# ----------------------------------------------------------