from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from payments.models import PaymentTransaction
import json

User = get_user_model()


class RazorpayPaymentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='client_tester',
            email='client@example.com',
            password='TestPassword123!',
            role='client'
        )
        self.client = Client()
        self.client.force_login(self.user)

    def test_create_order(self):
        url = reverse('payments:create_order')
        response = self.client.post(
            url,
            data=json.dumps({
                'amount': 1500,
                'currency': 'INR',
                'transaction_type': 'wallet_deposit',
                'description': 'Test Milestone Deposit'
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['amount'], 150000)  # in paise
        self.assertTrue('order_id' in data)

        # Check that PaymentTransaction was saved
        txn = PaymentTransaction.objects.get(razorpay_order_id=data['order_id'])
        self.assertEqual(txn.amount, 1500)
        self.assertEqual(txn.status, 'created')

    def test_verify_payment(self):
        # 1. Create order
        create_url = reverse('payments:create_order')
        res1 = self.client.post(
            create_url,
            data=json.dumps({'amount': 2500}),
            content_type='application/json'
        )
        order_id = res1.json()['order_id']

        # 2. Verify payment
        verify_url = reverse('payments:verify_payment')
        res2 = self.client.post(
            verify_url,
            data=json.dumps({
                'razorpay_order_id': order_id,
                'razorpay_payment_id': 'pay_test_unit_123',
                'razorpay_signature': 'test_sig'
            }),
            content_type='application/json'
        )
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertEqual(data2['status'], 'success')

        # Check DB status
        txn = PaymentTransaction.objects.get(razorpay_order_id=order_id)
        self.assertEqual(txn.status, 'paid')
        self.assertEqual(txn.razorpay_payment_id, 'pay_test_unit_123')

    def test_payment_history_api(self):
        # Create a paid txn
        PaymentTransaction.objects.create(
            user=self.user,
            amount=500,
            currency='INR',
            razorpay_order_id='order_test_history_1',
            status='paid'
        )
        url = reverse('payments:payment_history')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertGreaterEqual(len(data['transactions']), 1)
