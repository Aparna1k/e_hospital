# billing/admin.py

from django.contrib import admin
from .models import Invoice, Payment

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'issue_date', 'due_date', 'total_amount', 'status')
    list_filter = ('status', 'issue_date', 'patient__user__username')
    search_fields = ('patient__user__username', 'description')
    date_hierarchy = 'issue_date'
    readonly_fields = ('issue_date',)

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('invoice', 'amount_paid', 'payment_date', 'method', 'transaction_id')
    list_filter = ('method', 'payment_date')
    search_fields = ('invoice__id', 'transaction_id')
    readonly_fields = ('payment_date',)