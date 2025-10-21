# billing/urls.py

from django.urls import path
from django.contrib.auth.decorators import login_required
from . import views

# NOTE: The root path for these URLs is 'billing/' (from e_hospitality/urls.py)
urlpatterns = [
    # 1. Invoice List View (Template View, uses invoice_list.html)
    # Correctly links to the InvoiceListView
    path('', login_required(views.InvoiceListView.as_view()), name='invoice_list'),
    
    # 2. Mock Payment Simulation (APIView for payment logic, but serves mock_payment.html on GET)
    # Correctly links to the payment page, requiring the invoice ID argument.
    path('pay/<int:invoice_id>/', login_required(views.MockPaymentAPIView.as_view()), name='mock_payment'),
    
    # 3. Quick Action: Generate Invoice (Placeholder for an Admin/Doctor action)
    path('generate/', login_required(views.GenerateInvoiceView.as_view()), name='generate_invoice'),
]