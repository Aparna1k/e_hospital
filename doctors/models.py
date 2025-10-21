# doctors/models.py (FINAL CORRECTED CODE)

from django.db import models
from accounts.models import User
from patients.models import PatientProfile 
from django.urls import reverse # <-- NEW IMPORT

class DoctorProfile(models.Model):
    """Stores doctor-specific professional and contact data."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, related_name='doctor_profile', 
                                 limit_choices_to={'role': User.Role.DOCTOR})
    specialization = models.CharField(max_length=100, blank=True)
    license_number = models.CharField(max_length=50, unique=True, blank=True)
    contact_number = models.CharField(max_length=15, blank=True)
    bio = models.TextField(blank=True, help_text="A brief biography or professional summary.")
    facility_name = models.CharField(max_length=100, default="Central E-Hospital")

    def __str__(self):
        return f"Dr. {self.user.username} ({self.specialization})"

class EPrescription(models.Model):
    """Stores a digital prescription issued by a doctor to a patient."""
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='prescribed_by', 
                                 limit_choices_to={'role': User.Role.DOCTOR})
    # Links to PatientProfile (from the 'patients' app)
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='prescriptions')
    
    date_prescribed = models.DateTimeField(auto_now_add=True)
    medication_name = models.CharField(max_length=100)
    dosage = models.CharField(max_length=50)
    instructions = models.TextField(help_text="Instructions for the patient (e.g., Take twice daily with food).")

    class Meta:
        ordering = ['-date_prescribed']
        verbose_name_plural = "E-Prescriptions"

    def __str__(self):
        return f"Rx for {self.patient.user.username} by Dr. {self.doctor.username}"
        
    # FIX: Add get_absolute_url to tell the CreateView where to redirect
    def get_absolute_url(self):
        # Assumes a URL pattern named 'prescription_detail' is defined in doctors/urls.py
        # e.g., path('prescriptions/<int:pk>/', views.PrescriptionDetailView.as_view(), name='prescription_detail')
        return reverse('prescription_detail', kwargs={'pk': self.pk})