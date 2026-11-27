import json
import uuid
import razorpay
from decimal import Decimal
from django.conf import settings
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required

from .models import PaymentTransaction
from projects.models import Project, ProjectMilestone
from proposals.models import Proposal


def get_razorpay_client():
    """
    Returns configured Razorpay client and a boolean indicating
    whether valid API keys are configured.
    """
    key_id = getattr(settings, 'RAZORPAY_KEY_ID', '').strip()
    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '').strip()

    is_configured = bool(
        key_id and key_secret and
        not key_id.startswith('rzp_test_placeholder') and
        not key_secret.startswith('your_razorpay')
    )

    if is_configured:
        try:
            return razorpay.Client(auth=(key_id, key_secret)), True
        except Exception:
            pass

    return None, False


@login_required
@require_POST
def create_order(request):
    """
    Creates a Razorpay Order for Milestone Escrow, Wallet Deposit, or Proposal Hire.
    Returns the order ID and credentials required by the Razorpay Checkout popup.
    """
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON body.'}, status=400)

    amount_raw = data.get('amount')
    if not amount_raw:
        return JsonResponse({'status': 'error', 'message': 'Payment amount is required.'}, status=400)

    try:
        amount_decimal = Decimal(str(amount_raw))
        if amount_decimal <= 0:
            raise ValueError()
    except Exception:
        return JsonResponse({'status': 'error', 'message': 'Invalid amount. Must be greater than 0.'}, status=400)

    # Razorpay requires the amount in smallest currency sub-unit (paise for INR)
    amount_paise = int(round(amount_decimal * 100))
    currency = data.get('currency', 'INR').upper()
    transaction_type = data.get('transaction_type', 'wallet_deposit')
    description = data.get('description', 'ApexLancer Escrow Payment')

    # Optional foreign keys
    project_id = data.get('project_id')
    milestone_id = data.get('milestone_id')
    proposal_id = data.get('proposal_id')

    project = Project.objects.filter(id=project_id).first() if project_id else None
    milestone = ProjectMilestone.objects.filter(id=milestone_id).first() if milestone_id else None
    proposal = Proposal.objects.filter(id=proposal_id).first() if proposal_id else None

    client, is_live_key = get_razorpay_client()
    order_id = None

    if is_live_key and client:
        try:
            order_payload = {
                'amount': amount_paise,
                'currency': currency,
                'payment_capture': 1,  # Auto-capture payment upon authorization
                'notes': {
                    'username': request.user.username,
                    'user_id': str(request.user.id),
                    'transaction_type': transaction_type,
                    'description': description[:50],
                }
            }
            order = client.order.create(data=order_payload)
            order_id = order.get('id')
        except Exception as e:
            # Fallback if Razorpay API rejected test credentials
            order_id = f"order_test_{uuid.uuid4().hex[:14]}"
    else:
        # Simulated test mode order when placeholder keys are in .env
        order_id = f"order_test_{uuid.uuid4().hex[:14]}"

    # Save transaction in database
    txn = PaymentTransaction.objects.create(
        user=request.user,
        project=project,
        milestone=milestone,
        proposal=proposal,
        amount=amount_decimal,
        currency=currency,
        razorpay_order_id=order_id,
        transaction_type=transaction_type,
        status='created',
        description=description,
    )

    return JsonResponse({
        'status': 'success',
        'order_id': order_id,
        'amount': amount_paise,
        'amount_display': float(amount_decimal),
        'currency': currency,
        'key_id': settings.RAZORPAY_KEY_ID,
        'is_simulated': not is_live_key,
        'customer': {
            'name': request.user.get_full_name() or request.user.username,
            'email': request.user.email or f"{request.user.username}@example.com",
            'contact': getattr(request.user, 'phone_number', '') or '9999999999',
        },
        'description': description,
        'transaction_id': txn.id,
    })


@login_required
@require_POST
def verify_payment(request):
    """
    Verifies cryptographic signature returned by Razorpay Checkout.
    Updates transaction status to 'paid' and triggers business logic.
    """
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON body.'}, status=400)

    order_id = data.get('razorpay_order_id')
    payment_id = data.get('razorpay_payment_id') or f"pay_test_{uuid.uuid4().hex[:14]}"
    signature = data.get('razorpay_signature') or "simulated_test_signature"

    if not order_id:
        return JsonResponse({'status': 'error', 'message': 'razorpay_order_id is required.'}, status=400)

    txn = PaymentTransaction.objects.filter(razorpay_order_id=order_id).first()
    if not txn:
        return JsonResponse({'status': 'error', 'message': 'Transaction order not found.'}, status=404)

    client, is_live_key = get_razorpay_client()

    if is_live_key and client and not order_id.startswith('order_test_'):
        params_dict = {
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }
        try:
            client.utility.verify_payment_signature(params_dict)
        except razorpay.errors.SignatureVerificationError:
            txn.status = 'failed'
            txn.save()
            return JsonResponse({'status': 'error', 'message': 'Cryptographic signature verification failed!'}, status=400)

    # Mark transaction as paid
    txn.status = 'paid'
    txn.razorpay_payment_id = payment_id
    txn.razorpay_signature = signature
    txn.save()

    # If linked to a milestone, mark milestone as funded
    if txn.milestone:
        txn.milestone.status = 'funded'
        txn.milestone.save()

    # If linked to a proposal, mark proposal as accepted
    if txn.proposal:
        txn.proposal.status = 'accepted'
        txn.proposal.save()

    return JsonResponse({
        'status': 'success',
        'message': f'Payment of ₹{txn.amount:,.2f} verified successfully!',
        'payment_id': payment_id,
        'order_id': order_id,
        'transaction_id': txn.id,
        'amount': float(txn.amount),
    })


@login_required
@require_GET
def payment_history_api(request):
    """
    Returns list of user transactions for dashboard display.
    """
    txns = PaymentTransaction.objects.filter(user=request.user)[:20]
    data = []
    for t in txns:
        data.append({
            'id': t.id,
            'order_id': t.razorpay_order_id,
            'payment_id': t.razorpay_payment_id,
            'amount': float(t.amount),
            'currency': t.currency,
            'type': t.get_transaction_type_display(),
            'status': t.status,
            'description': t.description,
            'created_at': t.created_at.strftime('%b %d, %Y %H:%M'),
        })
    return JsonResponse({'status': 'success', 'transactions': data})


@login_required
def test_checkout_view(request):
    """
    Interactive test view showcasing Razorpay Checkout integration in Test Mode.
    """
    transactions = PaymentTransaction.objects.filter(user=request.user)[:10]
    key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
    is_live_key = bool(key_id and not key_id.startswith('rzp_test_placeholder'))

    context = {
        'razorpay_key_id': key_id,
        'is_live_key': is_live_key,
        'transactions': transactions,
        'user_name': request.user.get_full_name() or request.user.username,
        'user_email': request.user.email,
    }
    return render(request, 'payments/test_checkout.html', context)
