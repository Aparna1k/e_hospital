# appointments/urls.py

from django.urls import path
from django.contrib.auth.decorators import login_required
from . import views

# NOTE: The root path for these URLs is 'appointments/' (from e_hospitality/urls.py)
urlpatterns = [
    # 1. Appointment List/Management View (Uses appointment_list.html)
    # This single view will display relevant appointments based on the user's role.
    path('', login_required(views.AppointmentListView.as_view()), name='appointment_list'),
    
    # 2. Appointment Booking Form (Allows patient to create a new appointment)
    path('book/', login_required(views.AppointmentBookingView.as_view()), name='appointment_booking_form'),
    
    # 3. Appointment Detail/Action Page (e.g., to confirm or cancel from a template)
    # The 'pk' (primary key) is used to identify the specific appointment.
    path('<int:pk>/', login_required(views.AppointmentDetailView.as_view()), name='appointment_detail'),
]