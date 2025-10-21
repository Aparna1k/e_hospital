# patients/models.py

from django.db import models
from accounts.models import User

class PatientProfile(models.Model):
    """Stores patient-specific demographic and medical data."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, related_name='patient_profile',
                                limit_choices_to={'role': User.Role.PATIENT})
    date_of_birth = models.DateField(null=True, blank=True)
    contact_number = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    blood_type = models.CharField(max_length=3, blank=True)
    allergies = models.TextField(blank=True, help_text="List known allergies (e.g., Penicillin, Latex).")

    def __str__(self):
        return f"Profile of {self.user.username}"

class MedicalRecord(models.Model):
    """Stores entries for patient medical history created by a doctor."""
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='medical_records')
    # Link to the User model, filtered for doctors
    doctor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, limit_choices_to={'role': User.Role.DOCTOR})
    
    record_date = models.DateTimeField(auto_now_add=True)
    diagnosis = models.TextField(help_text="The official diagnosis or condition.")
    treatment = models.TextField(help_text="Treatment administered or recommended.")
    notes = models.TextField(blank=True, help_text="General observation notes.")

    class Meta:
        ordering = ['-record_date']
        verbose_name = "Medical Record Entry"

    def __str__(self):
        return f"Record for {self.patient.user.username} on {self.record_date.strftime('%Y-%m-%d')}"