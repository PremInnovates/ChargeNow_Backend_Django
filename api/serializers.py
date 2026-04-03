"""
Serializers for ChargeNow API.
"""
from rest_framework import serializers
from .models import User, VanOperator, UserVehicle, ChargingVan, Request, Booking, Payment, Feedback
import re
from rest_framework import serializers
from .models import Booking, Payment

class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    class Meta:
        model = User
        fields = ['user_id', 'user_name', 'user_email', 'user_phone', 'user_address', 'role', 'created_at']
        read_only_fields = ['user_id', 'created_at']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for User registration"""
    class Meta:
        model = User
        fields = ['user_name', 'user_email', 'user_password', 'user_phone', 'user_address']


class VanOperatorSerializer(serializers.ModelSerializer):
    """Serializer for Van Operator model"""
    class Meta:
        model = VanOperator
        fields = ['operator_id', 'operator_name', 'operator_email', 'operator_phone', 
                  'operator_license', 'operator_status', 'role','is_verified','created_at']
        read_only_fields = ['operator_id', 'created_at']



class VanOperatorRegistrationSerializer(serializers.ModelSerializer):
    operator_license = serializers.FileField()

    def validate_operator_license_doc(self, file):
        allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']

        if not file.name.lower().endswith(tuple(allowed_extensions)):
            raise serializers.ValidationError(
                "Only PDF or image files (JPG, JPEG, PNG) are allowed"
            )

        if file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("File size must be under 5MB")

        return file


    """Serializer for Operator registration"""
    class Meta:
        model = VanOperator
        fields = ['operator_name', 'operator_email', 'operator_password', 
                  'operator_phone', 'operator_license']

# class ForgotPasswordSerializer(serializers.Serializer):
#     email = serializers.EmailField()
#     new_password = serializers.CharField()



class UserVehicleSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.user_name', read_only=True)

    class Meta:
        model = UserVehicle
        fields = [
            'vehicle_id',
            'user',          # FK field (write internally)
            'user_name',     # readable for Flutter
            'vehicle_company',
            'vehicle_name',
            'vehicle_model',
            'vehicle_number',
            'created_at'
        ]
        read_only_fields = ['vehicle_id', 'created_at', 'user']

        extra_kwargs = {
            'vehicle_number': {
                'error_messages': {
                    'unique': 'This vehicle is already registered'
                }
            }
        }

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['user_id'] = request.user['id']
        return super().create(validated_data)


class ChargingVanSerializer(serializers.ModelSerializer):
    """Serializer for Charging Van model"""
    class Meta:
        model = ChargingVan
        fields = ['van_id', 'van_number', 'operator_id','vanoperator_latitude', 'vanoperator_longitude',   'battery_capacity', 'created_at']
        read_only_fields = ['van_id', 'created_at']




class RequestSerializer(serializers.ModelSerializer):
    """Serializer for Request model"""
    
    ### CHANGE: explicitly defining charfields to pull names from related models
    user_name = serializers.CharField(source='user.user_name', read_only=True)
    operator_name = serializers.CharField(source='operator.operator_name', read_only=True)
    vehicle_number = serializers.CharField(source='vehicle.vehicle_number', read_only=True)
    vehicle_name = serializers.CharField(source='vehicle.vehicle_name', read_only=True)

    class Meta:
        model = Request
        ### CHANGE: Replaced IDs with names in the fields list
        fields = [
            'request_id',
            'user_name',      # Replaces user_id
            'operator_name',  # Replaces operator_id
            'vehicle_name',   # Extra detail
            'vehicle_number', # Replaces vehicle_id
            'user_latitude',
            'user_longitude',
            'amount',
            'request_status',
            'created_at',
        ]
        read_only_fields = ['request_id', 'created_at']



   



class BookingSerializer(serializers.ModelSerializer):

    request_id = serializers.IntegerField(
        source='request.request_id',
        read_only=True
    )

    operator_name = serializers.CharField(
        source='operator.operator_name',
        read_only=True
    )

    user_name = serializers.CharField(
        source='request.user.user_name',
        read_only=True
    )

    vehicle_name = serializers.CharField(
        source='request.vehicle.vehicle_name',
        read_only=True
    )

    vehicle_number = serializers.CharField(
        source='request.vehicle.vehicle_number',
        read_only=True
    )

    amount = serializers.IntegerField(source="request.amount")

    # -------- ADD THIS FIELD --------
    payments = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'booking_id',
            'request_id',
            'operator',
            'operator_name',
            'user_name',
            "amount",
            'vehicle_name',
            'vehicle_number',
            'booking_status',
            'created_at',
            'start_time',    
            'end_time',  
            'payments' 
        ]

        read_only_fields = ['booking_id', 'created_at']

    # -------- PAYMENT METHOD --------
    def get_payments(self, obj):

        payments = Payment.objects.filter(booking=obj)

        return [
            {
                "payment_id": p.payment_id,
                "payment_status": p.payment_status
            }
            for p in payments
        ]



class PaymentSerializer(serializers.ModelSerializer):

    user_name = serializers.CharField(
        source='user.user_name',
        read_only=True
    )

    operator_name = serializers.CharField(
        source='operator.operator_name',
        read_only=True
    )

    booking_id = serializers.IntegerField(
        source='booking.booking_id',
        read_only=True
    )

    class Meta:
        model = Payment
        fields = [
            'payment_id',
            'booking',
            'booking_id',
            'user',
            'user_name',
            'operator',
            'operator_id',
            'operator_name',
            'amount',
            'payment_method',
            'payment_status',
            'created_at'
        ]
        read_only_fields = ['payment_id', 'created_at']


class FeedbackSerializer(serializers.ModelSerializer):

    user_name = serializers.CharField(source='user.user_name', read_only=True)
    operator_name = serializers.CharField(source='operator.operator_name', read_only=True)

    class Meta:
        model = Feedback
        fields = [
            'feedback_id',
            'user',
            'operator',
            'booking',
            'user_name',
            'operator_name',
            'rating',
            'comments',
            'created_at'
        ]

        read_only_fields = [
            'feedback_id',
            'created_at',
            'user_name',
            'operator_name'
        ]




class LoginSerializer(serializers.Serializer):
    """Serializer for login request"""
    email = serializers.EmailField()
    password = serializers.CharField()


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(min_length=6)
    def validate_new_password(self, value):

        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters")

        if not re.search(r"[A-Z]", value):
            raise serializers.ValidationError("Password must contain uppercase letter")

        if not re.search(r"[0-9]", value):
            raise serializers.ValidationError("Password must contain number")

        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", value):
            raise serializers.ValidationError("Password must contain special character")

        return value


class SendOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)


class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6)
