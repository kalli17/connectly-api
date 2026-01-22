import json
import os
from django.contrib.auth import get_user_model
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from google.oauth2 import id_token
from google.auth.transport import requests
from allauth.socialaccount.models import SocialAccount
from posts.models import User as CustomUser

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
def google_login(request):
    """
    Handle Google OAuth login
    
    Request body:
    {
        "token": "google_id_token",
        "access_token": "google_access_token" (optional)
    }
    
    Returns:
    {
        "token": "auth_token",
        "user": {user_data},
        "created": true/false
    }
    """
    try:
        data = request.data
        google_token = data.get('token')
        
        if not google_token:
            return Response({
                'error': 'Google token is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verify Google token
        try:
            # Get Client ID from environment variable
            CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
            idinfo = id_token.verify_oauth2_token(
                google_token, 
                requests.Request(), 
                CLIENT_ID
            )
            
            # Token is valid, extract user info
            google_user_id = idinfo['sub']
            email = idinfo.get('email')
            name = idinfo.get('name', '')
            picture = idinfo.get('picture', '')
            
            if not email:
                return Response({
                    'error': 'Email not provided by Google'
                }, status=status.HTTP_400_BAD_REQUEST)
            
        except ValueError as e:
            # Invalid token
            return Response({
                'error': 'Invalid Google token',
                'details': str(e)
            }, status=status.HTTP_401_UNAUTHORIZED)
        except Exception as e:
            return Response({
                'error': 'Token verification failed',
                'details': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # Check if social account exists
        try:
            social_account = SocialAccount.objects.get(
                provider='google',
                uid=google_user_id
            )
            user = social_account.user
            created = False
            
        except SocialAccount.DoesNotExist:
            # Create or get user by email
            try:
                # Check if custom User model has this email
                custom_user = CustomUser.objects.filter(email=email).first()
                
                if custom_user:
                    # Link existing custom user to Google account
                    # Create Django User if doesn't exist
                    django_user, _ = User.objects.get_or_create(
                        username=email.split('@')[0],
                        defaults={
                            'email': email,
                            'first_name': name.split()[0] if name else '',
                            'last_name': ' '.join(name.split()[1:]) if len(name.split()) > 1 else ''
                        }
                    )
                else:
                    # Create new Django user
                    username = email.split('@')[0]
                    # Handle duplicate usernames
                    base_username = username
                    counter = 1
                    while User.objects.filter(username=username).exists():
                        username = f"{base_username}{counter}"
                        counter += 1
                    
                    django_user = User.objects.create_user(
                        username=username,
                        email=email,
                        first_name=name.split()[0] if name else '',
                        last_name=' '.join(name.split()[1:]) if len(name.split()) > 1 else ''
                    )
                    
                    # Create corresponding custom user
                    custom_user = CustomUser.objects.create(
                        username=username,
                        email=email
                    )
                
                # Create social account link
                social_account = SocialAccount.objects.create(
                    user=django_user,
                    provider='google',
                    uid=google_user_id,
                    extra_data={
                        'email': email,
                        'name': name,
                        'picture': picture
                    }
                )
                
                user = django_user
                created = True
                
            except Exception as e:
                return Response({
                    'error': 'Failed to create user',
                    'details': str(e)
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # Get or create auth token
        token, _ = Token.objects.get_or_create(user=user)
        
        # Get custom user for response
        try:
            custom_user = CustomUser.objects.get(email=email)
            user_data = {
                'id': custom_user.id,
                'username': custom_user.username,
                'email': custom_user.email,
                'created_at': custom_user.created_at
            }
        except CustomUser.DoesNotExist:
            user_data = {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
        
        return Response({
            'token': token.key,
            'user': user_data,
            'created': created,
            'message': 'Login successful' if not created else 'Account created and logged in'
        }, status=status.HTTP_200_OK if not created else status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({
            'error': 'An unexpected error occurred',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def logout_view(request):
    """
    Logout user by deleting their auth token
    
    Headers:
    Authorization: Token <auth_token>
    """
    try:
        # Delete the user's token
        request.user.auth_token.delete()
        return Response({
            'message': 'Successfully logged out'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({
            'error': 'Logout failed',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def current_user(request):
    """
    Get current authenticated user's information
    
    Headers:
    Authorization: Token <auth_token>
    """
    try:
        user = request.user
        
        # Get custom user if exists
        try:
            custom_user = CustomUser.objects.get(email=user.email)
            return Response({
                'id': custom_user.id,
                'username': custom_user.username,
                'email': custom_user.email,
                'created_at': custom_user.created_at,
                'is_authenticated': True
            }, status=status.HTTP_200_OK)
        except CustomUser.DoesNotExist:
            return Response({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_authenticated': True
            }, status=status.HTTP_200_OK)
            
    except Exception as e:
        return Response({
            'error': 'Failed to get user information',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
