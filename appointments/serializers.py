# appointments/serializers.py

from rest_framework import serializers
from .models import Appointment
from patients.models import PatientProfile
from doctors.models import DoctorProfile

class AppointmentSerializer(serializers.ModelSerializer):
    """
    Serializer for creating, viewing, and updating appointments.
    """
    patient_username = serializers.CharField(source='patient.user.username', read_only=True)
    doctor_username = serializers.CharField(source='doctor.user.username', read_only=True)
    doctor_specialization = serializers.CharField(source='doctor.specialization', read_only=True)
    
    class Meta:
        model = Appointment
        fields = ('id', 'patient', 'patient_username', 'doctor', 'doctor_username', 
                  'doctor_specialization', 'start_time', 'end_time', 'reason', 'status', 'created_at')
        read_only_fields = ('patient', 'status', 'created_at')
        
    def validate(self, data):
        """
        Check for time conflicts and ensure end_time > start_time.
        The unique_doctor_time constraint in the model handles doctor overlaps,
        but we validate time logic here.
        """
        start_time = data.get('start_time')
        end_time = data.get('end_time')

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError("End time must be after start time.")
        
        # Check if the doctor ID exists
        doctor_pk = data.get('doctor')
        if doctor_pk:
            try:
                DoctorProfile.objects.get(pk=doctor_pk.pk)
            except DoctorProfile.DoesNotExist:
                raise serializers.ValidationError({"doctor": "Invalid Doctor ID."})
                
        return data