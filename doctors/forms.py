# doctors/forms.py (FINAL CORRECTED CODE)

from django import forms
from .models import DoctorProfile, EPrescription 
# NOTE: PatientProfile import is now assumed available via .models

class DoctorProfileForm(forms.ModelForm):
    """
    Form for doctors to edit their professional profile details.
    """
    class Meta:
        model = DoctorProfile
        fields = [
            'specialization', 
            'license_number', 
            'contact_number', 
            'bio',
        ]
        
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'specialization': forms.TextInput(attrs={'placeholder': 'e.g., Cardiology, Pediatrics'}),
        }

class EPrescriptionForm(forms.ModelForm):
    """
    Form used by PrescriptionCreateView for doctors to issue prescriptions.
    """
    class Meta:
        model = EPrescription
        fields = [
            'patient', # <-- This field will now correctly default to a ModelChoiceField (<select>)
            'medication_name', 
            'dosage', 
            'instructions',
        ]
        
        widgets = {
            # REMOVED: 'patient': forms.TextInput(...) 
            # Django will now use the correct SELECT widget by default.
            
            'instructions': forms.Textarea(attrs={'rows': 4, 'placeholder': 'E.g., Take twice daily with food for 7 days. Do not drink alcohol.'}),
            'medication_name': forms.TextInput(attrs={'placeholder': 'e.g., Amoxicillin'}),
            'dosage': forms.TextInput(attrs={'placeholder': 'e.g., 500mg, 1 tablet'}),
        }