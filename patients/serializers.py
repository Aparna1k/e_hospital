# patients/serializers.py

from rest_framework import serializers
from .models import PatientProfile, MedicalRecord

class PatientProfileSerializer(serializers.ModelSerializer):
    """Serializer for reading and updating patient profile information."""
    username = serializers.CharField(source='user.username', read_only=True)
    # The 'user' field is required to link the profile to a user during creation (though restricted by the view)
    user = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = PatientProfile
        fields = ('user', 'username', 'date_of_birth', 'contact_number', 'address', 'blood_type', 'allergies')

class MedicalRecordSerializer(serializers.ModelSerializer):
    """Serializer for medical records, handling read/write access."""
    doctor_name = serializers.CharField(source='doctor.username', read_only=True)
    patient_username = serializers.CharField(source='patient.user.username', read_only=True)
    
    class Meta:
        model = MedicalRecord
        fields = ('id', 'patient', 'patient_username', 'doctor', 'doctor_name', 'record_date', 'diagnosis', 'treatment', 'notes')
        read_only_fields = ('record_date', 'doctor') # Doctor is set by the request user