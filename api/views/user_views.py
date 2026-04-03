from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
# from rest_framework.permissions import IsAuthenticated
from math import radians, cos, sin, asin, sqrt
# from decimal import Decimal
from api.models import ChargingVan,VanOperator
from math import radians, sin, cos, sqrt, atan2
from ..models import User, UserVehicle, Request, Booking, Payment, Feedback, VanOperator
from ..serializers import (
    UserSerializer, UserVehicleSerializer, RequestSerializer, 
    BookingSerializer, PaymentSerializer, FeedbackSerializer
)
from ..permissions import IsUser
import requests
from django.conf import settings
from battery_model.predict import predict_battery

class BatteryHealthCheckView(APIView):
    permission_classes = [IsUser]

    def post(self, request):
        try:
            data = request.data

            mapped_data = {
                "age": int(data['age']),
                "km": int(data['km']),
                "fast_charging": {"Low": 0, "Medium": 1, "High": 2}[data['fast_charging']],
                "cycles": int(data['cycles']),
                "charge_level": int(data['charge_level']),
                "overnight": 1 if data['overnight'] == "Yes" else 0,
                "driving_style": 1 if data['driving_style'] == "Aggressive" else 0,
                "range_drop": int(data['range_drop']),
                "drain_speed": 1 if data['drain_speed'] == "Fast" else 0,
                "charge_time": 1 if data['charge_time'] == "Yes" else 0,
            }

            result = predict_battery(mapped_data)

            return Response({
                "success": True,
                "message": "Battery Health Predicted Successfully",
                "data": result
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "success": False,
                "message": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

class UserProfileView(APIView):
    """Get and update user profile"""
    permission_classes = [IsUser]
    
    def get(self, request):
        try:
            user = User.objects.get(user_id=request.user['id'])
            serializer = UserSerializer(user)
            return Response({'success': True, 'data': serializer.data})
        except User.DoesNotExist:
            return Response({'success': False, 'message': 'User Not Found'}, 
                          status=status.HTTP_404_NOT_FOUND)
    
    def put(self, request):
        try:
            user = User.objects.get(user_id=request.user['id'])
            
            # Update fields
            if 'user_name' in request.data:
                user.user_name = request.data['user_name']
            if 'user_phone' in request.data:
                user.user_phone = request.data['user_phone']
            if 'user_email' in request.data:
                user.user_email = request.data['user_email']    
            if 'user_address' in request.data:
                user.user_address = request.data['user_address']
            
            user.save()
            serializer = UserSerializer(user)
            return Response({'success': True, 'message': 'Profile Updated', 'data': serializer.data})
        except User.DoesNotExist:
            return Response({'success': False, 'message': 'User Not Found'}, 
                          status=status.HTTP_404_NOT_FOUND)
        

class UserVehicleListView(APIView):
    permission_classes = [IsUser]

    def get(self, request):
        vehicles = UserVehicle.objects.filter(user_id=request.user['id'])
        serializer = UserVehicleSerializer(vehicles, many=True)
        return Response({'success': True, 'data': serializer.data})

    def post(self, request):
        serializer = UserVehicleSerializer(
            data=request.data,
            context={'request': request}   
        )

        if serializer.is_valid():
            serializer.save()
            return Response({
                'success': True,
                'message': 'Vehicle Added Successfully',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserVehicleDetailView(APIView):
    """Update and delete user vehicle"""
    permission_classes = [IsUser]
    
    def put(self, request, vehicle_id):
        try:
            vehicle = UserVehicle.objects.get(vehicle_id=vehicle_id, user_id=request.user['id'])
            
            if 'vehicle_company' in request.data:
                vehicle.vehicle_company = request.data['vehicle_company']
            if 'vehicle_name' in request.data:
                vehicle.vehicle_name = request.data['vehicle_name']
            if 'vehicle_model' in request.data:
                vehicle.vehicle_model = request.data['vehicle_model']
            if 'vehicle_number' in request.data:
                vehicle.vehicle_number = request.data['vehicle_number']
            
            vehicle.save()
            serializer = UserVehicleSerializer(vehicle)
            return Response({'success': True, 'message': 'Vehicle Updated', 'data': serializer.data})
        except UserVehicle.DoesNotExist:
            return Response({'success': False, 'message': 'Vehicle Not Found'}, 
                          status=status.HTTP_404_NOT_FOUND)
    
    def delete(self, request, vehicle_id):
        try:
            vehicle = UserVehicle.objects.get(vehicle_id=vehicle_id, user_id=request.user['id'])
            vehicle.delete()
            return Response({'success': True, 'message': 'Vehicle Deleted Successfully'})
        except UserVehicle.DoesNotExist:
            return Response({'success': False, 'message': 'Vehicle Not Found'}, 
                          status=status.HTTP_404_NOT_FOUND)


class NearbyOperatorsView(APIView):
    permission_classes = [IsUser] 

    def get(self, request):

        user_lat = request.GET.get('lat')
        user_lng = request.GET.get('lng')

        if not user_lat or not user_lng:
            return Response({"success": False, "message": "Location required"}, status=400)

        user_lat = float(user_lat)
        user_lng = float(user_lng)

        vans = ChargingVan.objects.filter(operator__isnull=False)

        data = []

        for van in vans:
            van_lat = float(van.vanoperator_latitude)
            van_lng = float(van.vanoperator_longitude)

            # skip if location not updated
            if van_lat == 0 or van_lng == 0:
                continue

            distance = self.calculate_distance(user_lat, user_lng, van_lat, van_lng)

            # 10km radius
            if distance <= 10:
                data.append({
                    "van_id": van.van_id,
                    "operator_id": van.operator_id,
                    "operator_name": van.operator.operator_name,
                    "latitude": van_lat,
                    "longitude": van_lng,
                    "distance_km": round(distance, 2)
                })

        return Response({"success": True, "data": data})

    def calculate_distance(self, lat1, lon1, lat2, lon2):
    
        R = 6371.0

        lat1 = radians(lat1)
        lon1 = radians(lon1)
        lat2 = radians(lat2)
        lon2 = radians(lon2)

        dlon = lon2 - lon1
        dlat = lat2 - lat1

        a = sin(dlat / 2)**2 + cos(lat1) * cos(lat2) * sin(dlon / 2)**2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))

        return R * c
# ========== REQUEST VIEWS ==========


class UserRequestListView(APIView):
    """Get user requests and create new request"""
    permission_classes = [IsUser]
    
    def get(self, request):
        requests = Request.objects.filter(user_id=request.user['id'])
        serializer = RequestSerializer(requests, many=True)
        return Response({'success': True, 'data': serializer.data})
    
    def post(self, request):
        operator_id = request.data.get('operator')

        if not VanOperator.objects.filter(pk=operator_id).exists():
            return Response(
                {"error": "Invalid operator ID"},
                status=400
            )

        serializer = RequestSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(
                user_id=request.user['id'],       # attach logged user
                vehicle_id=request.data.get('vehicle'),  # attach vehicle
                operator_id=operator_id,
                request_status=0
            )

            return Response({
                'success': True,
                'message': 'Request Created Successfully',
                'data': serializer.data
            }, status=201)

        return Response(serializer.errors, status=400)


class UserRequestDetailView(APIView):
    """Get request details"""
    permission_classes = [IsUser]
    
    def get(self, request, request_id):
        try:
            req = Request.objects.get(request_id=request_id, user_id=request.user['id'])
            serializer = RequestSerializer(req)
            return Response({'success': True, 'data': serializer.data})
        except Request.DoesNotExist:
            return Response({'success': False, 'message': 'Request Not Found'}, 
                          status=status.HTTP_404_NOT_FOUND)


# ========== BOOKING VIEWS ==========

class UserBookingListView(APIView):
    """Get user bookings"""
    permission_classes = [IsUser]
    
    def get(self, request):
        # Get bookings through requests
        user_requests = Request.objects.filter(user_id=request.user['id']).values_list('request_id', flat=True)
        bookings = Booking.objects.filter(request_id__in=user_requests)
        serializer = BookingSerializer(bookings, many=True)
        return Response({'success': True, 'data': serializer.data})


# ========== PAYMENT VIEWS ==========
class UserPaymentView(APIView):

    permission_classes = [IsUser]

    def get(self, request):

        payments = Payment.objects.filter(user=request.user['id']).order_by('-created_at')
        serializer = PaymentSerializer(payments, many=True)

        data = serializer.data

        # check feedback for each booking
        for payment in data:
            booking_id = payment.get('booking')

            feedback_exists = Feedback.objects.filter(
                booking_id=booking_id,
                user=request.user['id']
            ).exists()

            payment['feedback_given'] = feedback_exists

        return Response({
            'success': True,
            'data': data
        })



    def post(self, request):

        payment_id = request.data.get("razorpay_payment_id")

        # Razorpay API
        url = f"https://api.razorpay.com/v1/payments/{payment_id}"

        response = requests.get(
            url,
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )

        payment_data = response.json()

        method = payment_data.get("method")

        # Convert method to integer
        method_map = {
            "card": 1,
            "upi": 2,
            "netbanking": 3,
            "wallet": 4,
            "paylater": 5
        }

        payment_method = method_map.get(method, 2)

        data = request.data.copy()

        data['user'] = request.user['id']
        data['payment_method'] = payment_method
        data['payment_status'] = 1

        serializer = PaymentSerializer(data=data)

        if serializer.is_valid():

            serializer.save()

            return Response({
                'success': True,
                'message': 'Payment Done Successfully',
                'data': serializer.data
            }, status=201)

        return Response(serializer.errors, status=400)

    



# ========== FEEDBACK VIEWS ==========

class UserFeedbackView(APIView):
    """Submit feedback"""
    permission_classes = [IsUser]
    
    def post(self, request):
        data = request.data.copy()
        data['user'] = request.user['id']
        
        serializer = FeedbackSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response({   
                'success': True, 
                'message': 'Feedback Submitted Successfully',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
