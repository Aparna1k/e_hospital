# appointments/admin.py

from django.contrib import admin
from .models import Appointment

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'doctor', 'start_time', 'status', 'created_at')
    list_filter = ('status', 'start_time', 'doctor__specialization')
    search_fields = ('patient__user__username', 'doctor__user__username', 'reason')
    date_hierarchy = 'start_time'