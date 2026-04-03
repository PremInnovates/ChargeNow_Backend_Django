from django.contrib.auth.hashers import make_password, check_password

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from ..models import User, VanOperator
from ..serializers import LoginSerializer, UserRegistrationSerializer, VanOperatorRegistrationSerializer, ForgotPasswordSerializer, ResetPasswordSerializer
from ..authentication import generate_token

from rest_framework.parsers import MultiPartParser, FormParser

# for forgot and reset password
import secrets
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.cache import cache

import random
from django.core.cache import cache
from django.core.mail import send_mail

# from django.utils import timezone

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        # 1️ Try USER 
        try:
            user = User.objects.get(
                user_email=email,
            )
            if not check_password(password, user.user_password):
                raise User.DoesNotExist

            token = generate_token(
                user.user_id,
                user.user_email,
                1,
                user.user_name
            )
            return Response({
                'success': True,
                'message': 'Login Successfully',
                'token': token,
                'user': {
                    'id': user.user_id,
                    'name': user.user_name,
                    'email': user.user_email,
                    'role': 1   # USER
                }
            })
        except User.DoesNotExist:
            pass

        # 2️ Try OPERATOR login
        try:
            operator = VanOperator.objects.get(
                operator_email=email,
            )

            if not check_password(password, operator.operator_password):
                raise VanOperator.DoesNotExist
            token = generate_token(
                operator.operator_id,
                operator.operator_email,
                2,
                operator.operator_name
            )
            return Response({
                'success': True,
                'message': 'Login Successfully',
                'token': token,
                'user': {
                    'id': operator.operator_id,
                    'name': operator.operator_name,
                    'email': operator.operator_email,
                    'role': 2   # OPERATOR
                }
            })
        except VanOperator.DoesNotExist:
            pass

        # 3️ If neither matched
        return Response(
            {'success': False, 'message': 'Invalid Email Or Password'},
            status=status.HTTP_401_UNAUTHORIZED
        )

class UserRegisterView(APIView):
    """User registration endpoint"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if email already exists
        if User.objects.filter(user_email=serializer.validated_data['user_email']).exists():
            return Response({'success': False, 'message': 'Email Already Registered'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        user = User.objects.create(
            user_name=serializer.validated_data['user_name'],
            user_email=serializer.validated_data['user_email'],
            # user_password=serializer.validated_data['user_password'],
            user_password=make_password(serializer.validated_data['user_password']),
            user_phone=serializer.validated_data['user_phone'],
            user_address=serializer.validated_data['user_address'],
            role=1
        )
        
        token = generate_token(user.user_id, user.user_email, 1, user.user_name)
        
        return Response({
            'success': True,
            'message': 'Registration Successfully',
            'token': token,
            'user': {
                'id': user.user_id,
                'name': user.user_name,
                'email': user.user_email,
                'role': 1
            }
        }, status=status.HTTP_201_CREATED)





class OperatorRegisterView(APIView):
    """Van Operator registration endpoint"""
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]
  
    def post(self, request):
        # serializer = VanOperatorRegistrationSerializer(data=request.data, files=request.FILES)
        serializer = VanOperatorRegistrationSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if email already exists
        if VanOperator.objects.filter(operator_email=serializer.validated_data['operator_email']).exists():
            return Response({'success': False, 'message': 'Email Already Registered'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        operator = VanOperator.objects.create(
            operator_name=serializer.validated_data['operator_name'],
            operator_email=serializer.validated_data['operator_email'],
            # operator_password = serializer.validated_data['operator_password'],
            operator_password=make_password(serializer.validated_data['operator_password']),
            operator_phone=serializer.validated_data['operator_phone'],
            operator_license=serializer.validated_data.get('operator_license', ''),
            operator_status=0,
            role=2
        )
        
        token = generate_token(operator.operator_id, operator.operator_email, 2, operator.operator_name)
        
        return Response({
            'success': True,
            'message': 'Registration Successfully',
            'token': token,
            'user': {
                'id': operator.operator_id,
                'name': operator.operator_name,
                'email': operator.operator_email,
                'role': 2
            }
        }, status=status.HTTP_201_CREATED)
    
class SendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get("email")

        user = User.objects.filter(user_email=email).first()
        operator = VanOperator.objects.filter(operator_email=email).first()

        if not user and not operator:
            return Response({
                "success": False,
                "message": "Email Not Registered"
            }, status=404)

        otp = str(random.randint(100000, 999999))

        # Store OTP in cache for 5 minutes
        cache.set(email, otp, timeout=300)

        send_mail(
            "ChargeNow Password Reset OTP",
            f"Your OTP is {otp}",
            "yourproject@gmail.com",
            [email],
            fail_silently=False
        )

        return Response({
            "success": True,
            "message": "OTP Sent Successfully"
        })
    
class VerifyOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get("email")
        otp = request.data.get("otp")

        stored_otp = cache.get(email)

        if stored_otp is None:
            return Response({
                "success": False,
                "message": "OTP Expired"
            })

        if stored_otp != otp:
            return Response({
                "success": False,
                "message": "Invalid OTP"
            })

        return Response({
            "success": True,
            "message": "OTP Verified"
        })

class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get("email")
        password = request.data.get("password")

        hashed_password = make_password(password)

        user = User.objects.filter(user_email=email).first()

        if user:
            user.user_password = hashed_password
            user.save()
            cache.delete(email)

            return Response({
                "success": True,
                "message": "Password Updated Successfully"
            })

        operator = VanOperator.objects.filter(operator_email=email).first()

        if operator:
            operator.operator_password = hashed_password
            operator.save()
            cache.delete(email)

            return Response({
                "success": True,
                "message": "Password Updated Successfully"
            })

        return Response({
            "success": False,
            "message": "Email Not Found"
        })


# class ForgotPasswordView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):
#         serializer = ForgotPasswordSerializer(data=request.data)
#         if not serializer.is_valid():
#             return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#         email = serializer.validated_data['email']
#         new_password = serializer.validated_data['new_password']
#         hashed_password = make_password(new_password)

#         # 1️ Try USER
#         user = User.objects.filter(user_email=email).first()
#         if user:
#             user.user_password = hashed_password
#             user.save()
#             return Response({
#                 'success': True,
#                 'message': 'Password Updated Successfully'
#             })

#         # 2️ Try OPERATOR
#         operator = VanOperator.objects.filter(operator_email=email).first()
#         if operator:
#             operator.operator_password = hashed_password
#             operator.save()
#             return Response({
#                 'success': True,
#                 'message': 'Password Updated Successfully'
#             })

#         # 3️ Email not found
#         return Response({
#             'success': False,
#             'message': 'Email Not Registered'
#         }, status=status.HTTP_404_NOT_FOUND)

# class ForgotPasswordView(APIView):
#     permission_classes = [AllowAny]
#     def post(self, request):

#         serializer = ForgotPasswordSerializer(data=request.data)

#         if serializer.is_valid():

#             email = serializer.validated_data['email']

#             try:
#                 user = User.objects.get(email=email)
#             except User.DoesNotExist:
#                 return Response(
#                     {"message": "If account exists, reset link sent"},
#                     status=status.HTTP_200_OK
#                 )
#             uid = urlsafe_base64_encode(force_bytes(user.pk))
#             token = PasswordResetTokenGenerator().make_token(user)

#             cache.set(f"password_reset_{user.user_id}", timezone.now(), timeout=900)

#             reset_link = f"http://localhost:3000/reset-password/{uid}/{token}/"

#             send_mail(
#                 "Password Reset",
#                 f"Click the link to reset your password:\n{reset_link}",
#                 "yourgmail@gmail.com",
#                 [email],
#                 fail_silently=False
#             )

#             return Response(
#                 {"message": "Reset link sent to email"},
#                 status=status.HTTP_200_OK
#             )

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
# class ForgotPasswordView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):

#         serializer = ForgotPasswordSerializer(data=request.data)

#         if serializer.is_valid():

#             email = serializer.validated_data['email']

#             # Check USER
#             user = User.objects.filter(user_email=email).first()

#             if user:
#                 token = secrets.token_urlsafe(32)

#                 cache.set(
#                     f"password_reset_{token}",
#                     {"type": "user", "id": user.user_id},
#                     timeout=900
#                 )

#                 reset_link = f"http://localhost:3000/reset-password/{token}/"

#                 send_mail(
#                     "Password Reset",
#                     f"Click the link to reset your password:\n{reset_link}",
#                     "yourgmail@gmail.com",
#                     [email],
#                     fail_silently=False
#                 )

#                 return Response(
#                     {"message": "Reset link sent"},
#                     status=status.HTTP_200_OK
#                 )

#             # Check OPERATOR
#             operator = VanOperator.objects.filter(operator_email=email).first()

#             if operator:
#                 token = secrets.token_urlsafe(32)

#                 cache.set(
#                     f"password_reset_{token}",
#                     {"type": "operator", "id": operator.operator_id},
#                     timeout=900
#                 )

#                 reset_link = f"http://localhost:3000/reset-password/{token}/"

#                 send_mail(
#                     "Password Reset",
#                     f"Click the link to reset your password:\n{reset_link}",
#                     "yourgmail@gmail.com",
#                     [email],
#                     fail_silently=False
#                 )

#                 return Response(
#                     {"message": "Reset link sent"},
#                     status=status.HTTP_200_OK
#                 )

#             # If email not found
#             return Response(
#                 {"message": "If account exists, reset link sent"},
#                 status=status.HTTP_200_OK
#             )

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# class ResetPasswordView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):

#         serializer = ResetPasswordSerializer(data=request.data)

#         if serializer.is_valid():

#             token = serializer.validated_data['token']
#             new_password = serializer.validated_data['new_password']

#             reset_data = cache.get(f"password_reset_{token}")

#             if not reset_data:
#                 return Response(
#                     {"error": "Invalid or expired token"},
#                     status=status.HTTP_400_BAD_REQUEST
#                 )

#             user_type = reset_data["type"]
#             user_id = reset_data["id"]

#             if user_type == "user":

#                 user = User.objects.filter(user_id=user_id).first()

#                 if not user:
#                     return Response({"error": "User not found"}, status=404)

#                 user.user_password = make_password(new_password)
#                 user.save()

#             elif user_type == "operator":

#                 operator = VanOperator.objects.filter(operator_id=user_id).first()

#                 if not operator:
#                     return Response({"error": "Operator not found"}, status=404)

#                 operator.operator_password = make_password(new_password)
#                 operator.save()

#             # Delete token after use
#             cache.delete(f"password_reset_{token}")

#             return Response(
#                 {"message": "Password reset successful"},
#                 status=status.HTTP_200_OK
#             )

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)