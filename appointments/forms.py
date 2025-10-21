from django import forms
from django.forms import SplitDateTimeWidget, DateInput, TimeInput
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_datetime
from .models import Appointment
# Assuming DoctorProfile is in doctors.models
from doctors.models import DoctorProfile 

class FixedDateTimeField(forms.DateTimeField):
    """
    Custom DateTimeField to fix the 'list' object has no attribute 'strip' 
    error when used with SplitDateTimeWidget. 
    It manually joins the date and time strings before calling the parent method.
    """
    def to_python(self, value):
        # The SplitDateTimeWidget passes a list of [date_string, time_string]
        if isinstance(value, list) and len(value) == 2:
            date_part = value[0]
            time_part = value[1]
            
            # If both parts are non-empty, join them into a single string
            if date_part and time_part:
                value = f"{date_part} {time_part}"
            elif date_part or time_part:
                # If only one part is present, it will likely fail parse_datetime later,
                # but we let the standard validation handle missing data errors
                # by passing the partially filled value to the superclass.
                pass 
            else:
                # Both parts are empty
                value = None

        return super().to_python(value)


class AppointmentBookingForm(forms.ModelForm):
    """
    Form used by patients to book a new appointment.
    """
    # Override the fields with our custom FixedDateTimeField
    start_time = FixedDateTimeField(
        widget=SplitDateTimeWidget(
            date_attrs={'type': 'date', 'class': 'form-control'}, 
            time_attrs={'type': 'time', 'class': 'form-control'}
        ),
        label='Start Date and Time',
        required=True
    )
    
    end_time = FixedDateTimeField(
        widget=SplitDateTimeWidget(
            date_attrs={'type': 'date', 'class': 'form-control'}, 
            time_attrs={'type': 'time', 'class': 'form-control'}
        ),
        label='End Date and Time',
        required=True
    )

    # Overriding the doctor field to customize the queryset and display
    doctor = forms.ModelChoiceField(
        # Use only active doctors if a flag exists, otherwise all
        queryset=DoctorProfile.objects.all().order_by('user__last_name'),
        label="Select Doctor",
        # Note: 'user' is the reverse lookup from DoctorProfile to the User model
        to_field_name='pk', # We want the primary key of the DoctorProfile
        empty_label="--- Select a Doctor ---",
        widget=forms.Select(attrs={'class': 'form-control'}) # Apply styling
    )

    class Meta:
        model = Appointment
        # Fields the patient inputs. Patient and status are set by the view.
        fields = ['doctor', 'start_time', 'end_time', 'reason']
        widgets = {
            # Note: The widgets are defined in the field definitions above, 
            # but we keep this empty mapping for clarity on fields controlled here.
            'reason': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }
        labels = {
            'reason': 'Reason for Appointment',
        }
        
    def clean(self):
        """Additional validation for time sequence and overlap."""
        cleaned_data = super().clean()
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")
        doctor = cleaned_data.get("doctor")

        if start_time and end_time and doctor:
            # 1. Basic Time Sequence Check (Start time must be strictly before end time)
            if start_time >= end_time:
                # Add the error to the non-field errors or the end_time field
                self.add_error('end_time', "End time must be after the start time.")
                return cleaned_data

            # 2. Overlap Check with existing appointments for this doctor (excluding CANCELED/COMPLETED)
            overlapping_appointments = Appointment.objects.filter(
                doctor=doctor,
                start_time__lt=end_time, # Existing appt starts before new appt ends
                end_time__gt=start_time, # Existing appt ends after new appt starts
            ).exclude(
                status__in=[Appointment.AppointmentStatus.CANCELED, Appointment.AppointmentStatus.COMPLETED]
            )

            if self.instance.pk:
                # Exclude the current instance if we are updating (useful if you reuse this form for editing)
                overlapping_appointments = overlapping_appointments.exclude(pk=self.instance.pk)

            if overlapping_appointments.exists():
                raise forms.ValidationError(
                    "This time slot overlaps with another scheduled appointment for this doctor."
                )

        return cleaned_data
