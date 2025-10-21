# doctors/admin.py

from django.contrib import admin
from .models import DoctorProfile, EPrescription

@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'specialization', 'license_number', 'facility_name')
    search_fields = ('user__username', 'specialization')
    list_filter = ('specialization', 'facility_name')

@admin.register(EPrescription)
class EPrescriptionAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'medication_name', 'dosage', 'date_prescribed')
    list_filter = ('date_prescribed', 'doctor__username', 'medication_name')
    search_fields = ('patient__user__username', 'medication_name', 'instructions')
    readonly_fields = ('date_prescribed',)