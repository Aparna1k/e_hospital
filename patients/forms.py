# patients/forms.py (FINAL UPDATED CODE)

from django import forms
from .models import PatientProfile # Import your PatientProfile model

class PatientProfileForm(forms.ModelForm):
    """
    Form used for the PatientProfileUpdateView to allow patients
    to edit their medical and contact details.
    """
    class Meta:
        model = PatientProfile
        # Specify the fields the patient is allowed to edit
        fields = [
            'date_of_birth', 
            'contact_number', 
            'blood_type', 
            'allergies',
            # Include other fields from PatientProfile that need editing
        ]
        
        # Optional: Add custom labels or widgets here if needed
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'allergies': forms.Textarea(attrs={'rows': 3}),
        }