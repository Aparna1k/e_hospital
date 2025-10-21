# billing/serializers.py

from rest_framework import serializers
from .models import Invoice, Payment

class InvoiceSerializer(serializers.ModelSerializer):
    """Serializer for managing and viewing invoices."""
    patient_username = serializers.CharField(source='patient.user.username', read_only=True)
    
    class Meta:
        model = Invoice
        fields = ('id', 'patient', 'patient_username', 'appointment', 'issue_date', 
                  'due_date', 'total_amount', 'description', 'status')
        read_only_fields = ('issue_date', 'status')

class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for processing and viewing payments."""
    invoice_id = serializers.PrimaryKeyRelatedField(source='invoice', read_only=True)
    
    class Meta:
        model = Payment
        fields = ('id', 'invoice_id', 'payment_date', 'amount_paid', 'transaction_id', 'method')
        read_only_fields = ('payment_date', 'amount_paid') # Amount paid is derived from invoice