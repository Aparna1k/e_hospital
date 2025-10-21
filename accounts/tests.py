# accounts/tests.py

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from accounts.models import User

class AuthAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword123',
            'role': User.Role.PATIENT
        }
        self.user = User.objects.create_user(**self.user_data)
        self.login_url = reverse('token_obtain_pair')
        self.register_url = reverse('api_register')

    def test_user_registration(self):
        # Test successful registration
        new_user_data = self.user_data.copy()
        new_user_data['username'] = 'newuser'
        new_user_data['email'] = 'newuser@example.com'
        new_user_data['password2'] = 'testpassword123'
        
        response = self.client.post(self.register_url, new_user_data, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(User.objects.count(), 2)
        
    def test_login_success(self):
        # Test successful token login
        login_credentials = {
            'username': 'testuser',
            'password': 'testpassword123'
        }
        response = self.client.post(self.login_url, login_credentials, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_failure(self):
        # Test login with bad password
        login_credentials = {
            'username': 'testuser',
            'password': 'wrongpassword'
        }
        response = self.client.post(self.login_url, login_credentials, format='json')
        self.assertEqual(response.status_code, 401)