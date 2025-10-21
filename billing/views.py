# billing/views.py (FINAL BILLING MODULE VIEWS)

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404, render
from django.db import transaction
from django.utils import timezone
import uuid

# --- Template View Imports ---
from django.views.generic import ListView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
# -----------------------------

from .models import Invoice, Payment
from .serializers import InvoiceSerializer, PaymentSerializer
from accounts.models import User
from core.permissions import IsAdmin, IsPatient, IsDoctorOrAdmin
from rest_framework.exceptions import PermissionDenied


# =============================================================
# --- 1. DRF API VIEWS (Handles JSON/Data Operations) ---
# =============================================================

class InvoiceViewSet(viewsets.ModelViewSet):
    """
    API for managing invoices.
    - Patient: List/Retrieve own invoices (Read-only).
    - Admin/Doctor: Full CRUD (restricted use: mainly Admin/Billing Staff).
    """
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.PATIENT:
            # Patients see only their own invoices
            return Invoice.objects.filter(patient__user=user)
        # Doctor/Admin see all invoices
        return Invoice.objects.all()

    def get_permissions(self):
        """Restrict creation/update actions to Admin/Doctor."""
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsDoctorOrAdmin | IsAdmin] 
        return super().get_permissions()

    def perform_create(self, serializer):
        if self.request.user.role not in [User.Role.ADMIN, User.Role.DOCTOR]:
            raise PermissionDenied("Only Administrators or Doctors can create invoices.")
        serializer.save()


class MockPaymentAPIView(APIView):
    """
    Mock endpoint to simulate a payment transaction and update the invoice status.
    Uses the template view for simulation.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, invoice_id):
        """Render the mock payment form page (mock_payment.html)."""
        invoice = get_object_or_404(Invoice, pk=invoice_id)
        
        # Security check: only the patient or admin can view the payment page
        if invoice.patient.user != request.user and request.user.role != User.Role.ADMIN:
            raise PermissionDenied("You can only view your own payment page.")

        if invoice.status == Invoice.InvoiceStatus.PAID:
            # Instead of a JSON response, maybe redirect the user to a 'paid' status page
            return render(request, 'billing/mock_payment.html', {'invoice': invoice, 'paid_message': 'This invoice has already been paid.'})

        context = {
            'invoice': invoice,
            'amount': invoice.total_amount,
            'patient': invoice.patient.user.username
        }
        return render(request, 'billing/mock_payment.html', context)

    @transaction.atomic
    def post(self, request, invoice_id):
        """Simulate the payment and create a Payment object."""
        invoice = get_object_or_404(Invoice, pk=invoice_id)
        
        # Security check (should match the GET check)
        if invoice.patient.user != request.user and request.user.role != User.Role.ADMIN:
            raise PermissionDenied("You can only pay your own invoices.")

        if invoice.status == Invoice.InvoiceStatus.PAID:
            return Response({"detail": "This invoice has already been paid."}, status=status.HTTP_400_BAD_REQUEST)

        # Simulate successful payment processing
        payment_method = request.data.get('method', 'CARD')
        
        # 1. Create the Payment record
        payment = Payment.objects.create(
            invoice=invoice,
            amount_paid=invoice.total_amount, # Assumes full payment
            transaction_id=str(uuid.uuid4()),
            method=payment_method
        )
        
        # In a complete system, you'd handle the Payment model save/logic here.
        # Note: If Payment model save() automatically updates Invoice status, this is correct.
        
        return Response({
            "message": "Payment successful.",
            "invoice_id": invoice.id,
            "transaction_id": payment.transaction_id,
            "amount": str(payment.amount_paid)
        }, status=status.HTTP_200_OK)


# =============================================================
# --- 2. TEMPLATE VIEWS (For HTML Rendering) ---
# =============================================================

class InvoiceListView(LoginRequiredMixin, ListView):
    """
    View to display a list of invoices for the current user.
    Uses the logic from InvoiceViewSet.get_queryset to filter by role.
    """
    model = Invoice
    template_name = 'billing/invoice_list.html'
    context_object_name = 'invoices'

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.PATIENT:
            # Patients see only their own invoices
            return Invoice.objects.filter(patient__user=user)
        # Doctors and Admins see all invoices
        return Invoice.objects.all()

class GenerateInvoiceView(LoginRequiredMixin, TemplateView):
    """
    Placeholder view for the 'Generate Invoice' quick action button.
    Will render a form for Admin/Doctor to create a new invoice.
    """
    template_name = 'billing/generate_invoice_form.html'
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow Admin/Doctor to access this form
        if request.user.role not in [User.Role.ADMIN, User.Role.DOCTOR]:
            raise PermissionDenied("You do not have permission to generate invoices.")
        return super().dispatch(request, *args, **kwargs)