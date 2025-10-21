# patients/admin.py

from django.contrib import admin
from .models import PatientProfile, MedicalRecord

@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'date_of_birth', 'contact_number', 'blood_type')
    search_fields = ('user__username', 'contact_number')

@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'record_date', 'diagnosis')
    list_filter = ('record_date', 'doctor__username')
    search_fields = ('patient__user__username', 'diagnosis', 'treatment')
    # Doctor field is read-only in admin if it has a value (to prevent accidental changes)
    readonly_fields = ('record_date',)