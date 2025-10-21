# billing/models.py

from django.db import models
from patients.models import PatientProfile
from doctors.models import DoctorProfile
from appointments.models import Appointment

class Invoice(models.Model):
    """
    Represents an invoice generated for services provided to a patient.
    """
    class InvoiceStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Payment'
        PAID = 'PAID', 'Paid'
        CANCELED = 'CANCELED', 'Canceled'

    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='invoices')
    appointment = models.OneToOneField(Appointment, on_delete=models.SET_NULL, null=True, blank=True, 
                                       related_name='invoice', help_text="The appointment this invoice is linked to.")
    
    issue_date = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField()
    
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    description = models.TextField(help_text="Description of the services (e.g., Consultation Fee, Lab Tests).")
    
    status = models.CharField(
        max_length=10,
        choices=InvoiceStatus.choices,
        default=InvoiceStatus.PENDING
    )

    class Meta:
        ordering = ['-issue_date']
        verbose_name_plural = "Invoices"

    def __str__(self):
        return f"Invoice #{self.id} for {self.patient.user.username} - {self.status}"


class Payment(models.Model):
    """
    Records a successful payment against a specific invoice.
    """
    class PaymentMethod(models.TextChoices):
        CARD = 'CARD', 'Credit/Debit Card'
        CASH = 'CASH', 'Cash'
        TRANSFER = 'TRANSFER', 'Bank Transfer'

    invoice = models.OneToOneField(Invoice, on_delete=models.CASCADE, related_name='payment', 
                                   help_text="The invoice this payment settles.")
    
    payment_date = models.DateTimeField(auto_now_add=True)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_id = models.CharField(max_length=100, unique=True, blank=True)
    
    method = models.CharField(
        max_length=10,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CARD
    )
    
    def __str__(self):
        return f"Payment of {self.amount_paid} for Invoice #{self.invoice.id}"

    # Override save method to automatically update the invoice status
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update the linked Invoice status to PAID
        if self.invoice.status != Invoice.InvoiceStatus.PAID:
            self.invoice.status = Invoice.InvoiceStatus.PAID
            self.invoice.save()