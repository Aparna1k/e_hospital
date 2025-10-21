# doctors/serializers.py

from rest_framework import serializers
from .models import DoctorProfile, EPrescription
from patients.models import PatientProfile

class DoctorProfileSerializer(serializers.ModelSerializer):
    """Serializer for reading and updating doctor profile information."""
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = DoctorProfile
        fields = ('user', 'username', 'specialization', 'license_number', 'contact_number', 'bio', 'facility_name')
        read_only_fields = ('user',)

class EPrescriptionSerializer(serializers.ModelSerializer):
    """Serializer for creating and viewing e-prescriptions."""
    doctor_name = serializers.CharField(source='doctor.username', read_only=True)
    patient_username = serializers.CharField(source='patient.user.username', read_only=True)
    
    # Custom validation for the 'patient' field
    def validate_patient(self, patient_profile_pk):
        try:
            # Check if the PatientProfile exists before saving
            PatientProfile.objects.get(pk=patient_profile_pk)
            return patient_profile_pk
        except PatientProfile.DoesNotExist:
            raise serializers.ValidationError("Invalid Patient ID provided.")
            
    class Meta:
        model = EPrescription
        fields = ('id', 'doctor', 'doctor_name', 'patient', 'patient_username', 'date_prescribed', 'medication_name', 'dosage', 'instructions')
        read_only_fields = ('doctor', 'date_prescribed')