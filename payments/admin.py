from django.contrib import admin
from .models import PaymentTransaction


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        'razorpay_order_id',
        'user',
        'amount',
        'currency',
        'transaction_type',
        'status',
        'razorpay_payment_id',
        'created_at',
    )
    list_filter = ('status', 'transaction_type', 'currency', 'created_at')
    search_fields = ('razorpay_order_id', 'razorpay_payment_id', 'user__username', 'user__email', 'description')
    readonly_fields = ('created_at', 'updated_at')
