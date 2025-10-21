# appointments/models.py

from django.db import models
from accounts.models import User
from patients.models import PatientProfile
from doctors.models import DoctorProfile

class Appointment(models.Model):
    """
    Represents a scheduled appointment between a patient and a doctor.
    """

    class AppointmentStatus(models.TextChoices):
        SCHEDULED = 'SCHEDULED', 'Scheduled'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELED = 'CANCELED', 'Canceled'
        RESCHEDULED = 'RESCHEDULED', 'Rescheduled'

    # Patient who booked the appointment (FK to PatientProfile)
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='appointments')
    
    # Doctor who the appointment is with (FK to DoctorProfile)
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='scheduled_appointments')
    
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    
    reason = models.TextField(max_length=500, help_text="Reason for the appointment.")
    
    status = models.CharField(
        max_length=20,
        choices=AppointmentStatus.choices,
        default=AppointmentStatus.SCHEDULED
    )
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_time']
        # Ensure no two appointments overlap for the same doctor
        constraints = [
            models.UniqueConstraint(fields=['doctor', 'start_time'], name='unique_doctor_time')
        ]

    def __str__(self):
        return f"Appt #{self.id}: {self.patient.user.username} with Dr. {self.doctor.user.username} at {self.start_time.strftime('%Y-%m-%d %H:%M')}"