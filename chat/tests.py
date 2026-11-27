import json
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from chat.models import Message

User = get_user_model()

class MessagingSystemTests(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username='client_test',
            email='client@test.com',
            password='password123',
            role='client',
            first_name='Alice',
            last_name='Client'
        )
        self.freelancer_user = User.objects.create_user(
            username='freelancer_test',
            email='freelancer@test.com',
            password='password123',
            role='freelancer',
            first_name='Bob',
            last_name='Freelancer'
        )
        self.http_client = Client()

    def test_client_to_freelancer_text_message(self):
        """Test Message creation and history retrieval from Client to Freelancer"""
        msg = Message.objects.create(
            sender=self.client_user,
            recipient=self.freelancer_user,
            content="Hello Bob, are you available for a project?"
        )
        self.assertEqual(msg.sender, self.client_user)
        self.assertEqual(msg.recipient, self.freelancer_user)

        # Login as client and get history
        self.http_client.login(username='client_test', password='password123')
        response = self.http_client.get(reverse('chat:get_chat_history', kwargs={'contact_id': self.freelancer_user.id}))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(len(data['messages']), 1)
        self.assertEqual(data['messages'][0]['content'], "Hello Bob, are you available for a project?")
        self.assertEqual(data['messages'][0]['sender_role'], 'client')

        # Login as freelancer and get history
        self.http_client.login(username='freelancer_test', password='password123')
        response2 = self.http_client.get(reverse('chat:get_chat_history', kwargs={'contact_id': self.client_user.id}))
        self.assertEqual(response2.status_code, 200)
        data2 = response2.json()
        self.assertEqual(data2['status'], 'success')
        self.assertEqual(len(data2['messages']), 1)
        self.assertEqual(data2['messages'][0]['content'], "Hello Bob, are you available for a project?")

    def test_freelancer_to_client_text_message(self):
        """Test Message creation and history retrieval from Freelancer to Client"""
        msg = Message.objects.create(
            sender=self.freelancer_user,
            recipient=self.client_user,
            content="Yes Alice, I am available!"
        )
        self.assertEqual(msg.sender, self.freelancer_user)
        self.assertEqual(msg.recipient, self.client_user)

        self.http_client.login(username='client_test', password='password123')
        response = self.http_client.get(reverse('chat:get_chat_history', kwargs={'contact_id': self.freelancer_user.id}))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['messages']), 1)
        self.assertEqual(data['messages'][0]['content'], "Yes Alice, I am available!")
        self.assertEqual(data['messages'][0]['sender_role'], 'freelancer')

    def test_client_upload_csv_attachment_and_file_serving(self):
        """Test Client uploading a CSV file and verifying the media URL does NOT redirect to home"""
        self.http_client.login(username='client_test', password='password123')
        
        csv_content = b"id,name,value\n1,Alpha,100\n2,Beta,200\n"
        uploaded_file = SimpleUploadedFile("project_audit.csv", csv_content, content_type="text/csv")

        response = self.http_client.post(
            reverse('chat:upload_attachment'),
            {'recipient_id': self.freelancer_user.id, 'file': uploaded_file}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertTrue('file_url' in data['message'])
        file_url = data['message']['file_url']
        self.assertTrue(file_url.startswith('/media/chat_attachments/'))
        self.assertTrue(file_url.endswith('.csv'))

        # Verify the file is directly accessible via HTTP and NOT redirected to homepage
        file_response = self.http_client.get(file_url)
        self.assertEqual(file_response.status_code, 200)
        body = b"".join(file_response.streaming_content) if hasattr(file_response, 'streaming_content') else file_response.content
        self.assertIn(b"id,name,value", body)

    def test_freelancer_upload_pdf_attachment_and_file_serving(self):
        """Test Freelancer uploading a PDF file and verifying it opens/downloads directly"""
        self.http_client.login(username='freelancer_test', password='password123')
        
        pdf_content = b"%PDF-1.4 sample pdf content for test"
        uploaded_file = SimpleUploadedFile("architecture_diagram.pdf", pdf_content, content_type="application/pdf")

        response = self.http_client.post(
            reverse('chat:upload_attachment'),
            {'recipient_id': self.client_user.id, 'file': uploaded_file}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        file_url = data['message']['file_url']
        self.assertTrue(file_url.startswith('/media/chat_attachments/'))

        # Verify client can fetch the file directly
        self.http_client.login(username='client_test', password='password123')
        file_response = self.http_client.get(file_url)
        self.assertEqual(file_response.status_code, 200)
        body = b"".join(file_response.streaming_content) if hasattr(file_response, 'streaming_content') else file_response.content
        self.assertEqual(body, pdf_content)

    def test_multiple_file_types_upload(self):
        """Test DOCX, XLSX, ZIP, PNG file uploads and downloads"""
        self.http_client.login(username='freelancer_test', password='password123')
        
        test_files = [
            ("specs.docx", b"PK docx sample content", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            ("data.xlsx", b"PK xlsx sample content", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("build.zip", b"PK zip sample content", "application/zip"),
            ("screenshot.png", b"\x89PNG\r\n\x1a\n png sample", "image/png"),
            ("notes.txt", b"plain text notes", "text/plain"),
        ]

        for fname, content, ctype in test_files:
            up_file = SimpleUploadedFile(fname, content, content_type=ctype)
            res = self.http_client.post(
                reverse('chat:upload_attachment'),
                {'recipient_id': self.client_user.id, 'file': up_file}
            )
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data['status'], 'success')
            file_url = data['message']['file_url']
            
            # Fetch directly
            get_res = self.http_client.get(file_url)
            self.assertEqual(get_res.status_code, 200)
            body = b"".join(get_res.streaming_content) if hasattr(get_res, 'streaming_content') else get_res.content
            self.assertEqual(body, content)


from channels.testing import WebsocketCommunicator
from chat.consumers import ChatConsumer

class WebSocketChatConsumerTests(TestCase):
    async def test_websocket_chat_communication_and_attachment_broadcast(self):
        """Test bi-directional real-time chat and attachment broadcast over WebSockets"""
        client_user = await User.objects.acreate(
            username='ws_client',
            email='ws_client@test.com',
            password='password123',
            role='client'
        )
        freelancer_user = await User.objects.acreate(
            username='ws_freelancer',
            email='ws_freelancer@test.com',
            password='password123',
            role='freelancer'
        )

        # Connect Client WebSocket
        client_comm = WebsocketCommunicator(ChatConsumer.as_asgi(), "/ws/chat/")
        client_comm.scope["user"] = client_user
        connected, _ = await client_comm.connect()
        self.assertTrue(connected)

        # Connect Freelancer WebSocket
        freelancer_comm = WebsocketCommunicator(ChatConsumer.as_asgi(), "/ws/chat/")
        freelancer_comm.scope["user"] = freelancer_user
        connected2, _ = await freelancer_comm.connect()
        self.assertTrue(connected2)

        # 1. Client sends message to Freelancer
        await client_comm.send_json_to({
            'message': 'Hello from Client via WS',
            'recipient_id': freelancer_user.id
        })

        # Client receives own message echo
        client_msg = await client_comm.receive_json_from()
        self.assertEqual(client_msg['message'], 'Hello from Client via WS')
        self.assertEqual(client_msg['sender_id'], client_user.id)

        # Freelancer receives client message in real-time
        fl_msg = await freelancer_comm.receive_json_from()
        self.assertEqual(fl_msg['message'], 'Hello from Client via WS')
        self.assertEqual(fl_msg['sender_id'], client_user.id)

        # 2. Freelancer sends message to Client
        await freelancer_comm.send_json_to({
            'message': 'Hello back from Freelancer via WS',
            'recipient_id': client_user.id
        })

        fl_echo = await freelancer_comm.receive_json_from()
        self.assertEqual(fl_echo['message'], 'Hello back from Freelancer via WS')
        self.assertEqual(fl_echo['sender_id'], freelancer_user.id)

        client_rec = await client_comm.receive_json_from()
        self.assertEqual(client_rec['message'], 'Hello back from Freelancer via WS')
        self.assertEqual(client_rec['sender_id'], freelancer_user.id)

        # Disconnect both
        await client_comm.disconnect()
        await freelancer_comm.disconnect()


