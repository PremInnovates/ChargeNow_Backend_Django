"""
Van Operator views for ChargeNow API.
Operator profile, requests, van management, charging operations.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from ..models import VanOperator, ChargingVan, Request, Booking, Payment, Feedback
from ..serializers import (
    VanOperatorSerializer, ChargingVanSerializer, RequestSerializer, 
    BookingSerializer, PaymentSerializer, FeedbackSerializer
)
from ..permissions import IsOperator
from decimal import Decimal
from django.utils import timezone


class OperatorProfileView(APIView):
    """Get and update operator profile"""
    permission_classes = [IsOperator]
    
    def get(self, request):
        try:
            operator = VanOperator.objects.get(operator_id=request.user['id'])
            serializer = VanOperatorSerializer(operator)
            return Response({'success': True, 'data': serializer.data})
        except VanOperator.DoesNotExist:
            return Response({'success': False, 'message': 'Operator Not Found'}, 
                          status=status.HTTP_404_NOT_FOUND)
    
    def put(self, request):
        try:
            operator = VanOperator.objects.get(operator_id=request.user['id'])
            
            if 'operator_name' in request.data:
                operator.operator_name = request.data['operator_name']
            if 'operator_phone' in request.data:
                operator.operator_phone = request.data['operator_phone']            
            if 'operator_email' in request.data:
                operator.operator_email = request.data['operator_email']
            
            operator.save()
            serializer = VanOperatorSerializer(operator)
            return Response({'success': True, 'message': 'Profile Updated', 'data': serializer.data})
        except VanOperator.DoesNotExist:
            return Response({'success': False, 'message': 'Operator Not Found'}, 
                          status=status.HTTP_404_NOT_FOUND)


# ========== STATUS VIEWS ==========
class OperatorStatusView(APIView): 
    """Set operator online/offline status"""
    permission_classes = [IsOperator]

    def put(self, request):
        try:
            operator = VanOperator.objects.get(operator_id=request.user['id'])
            new_status = request.data.get('status')

            if new_status not in [0, 1]:
                return Response(
                    {'success': False, 'message': 'Status must be 0 (offline) or 1 (online)'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # If trying to go ONLINE → apply restrictions
            if new_status == 1:

            # Check if operator is verified
                if operator.is_verified == 0:
                    return Response({
                        'success': False,
                        'message': 'Your account is not verified by admin'
                    }, status=status.HTTP_403_FORBIDDEN)

            #Check if van is assigned
                van = ChargingVan.objects.filter(operator=operator).first()
                if not van:
                    return Response({
                        'success': False,
                        'message': 'No van assigned. Contact admin.'
                    }, status=status.HTTP_403_FORBIDDEN)

        # If checks passed OR going offline
            operator.operator_status = new_status
            operator.save()

            status_text = 'online' if new_status == 1 else 'offline'

            return Response({
                'success': True,
                'message': f'You are now {status_text}',
                'status': new_status
            })

        except VanOperator.DoesNotExist:
            return Response(
                {'success': False, 'message': 'Operator Not Found'},
                status=status.HTTP_404_NOT_FOUND
            )


# ========== VAN VIEWS ==========
class OperatorVanView(APIView):
    permission_classes = [IsOperator]

    def get(self, request):
        operator_id = request.user['id']  # int from JWT

        van = ChargingVan.objects.filter(operator_id=operator_id).first()

        if not van:
            return Response(
                {'success': False, 'message': 'No Van Assigned'},
                status=200
            )

        serializer = ChargingVanSerializer(van)
        return Response(
            {'success': True, 'data': serializer.data},
            status=200
        )

class OperatorVanLocationUpdateView(APIView):
    permission_classes = [IsOperator]

    def put(self, request):
        operator_id = request.user['id']
        lat = request.data.get('latitude')
        lng = request.data.get('longitude')

        van = ChargingVan.objects.filter(operator_id=operator_id).first()

        if not van:
            return Response({"success": False, "message": "No Van Assigned"}, status=404)

        # Convert to Decimal
        van.vanoperator_latitude = Decimal(str(lat))
        van.vanoperator_longitude = Decimal(str(lng))
        van.save()

        print("UPDATED TO:", van.vanoperator_latitude, van.vanoperator_longitude)

        return Response({"success": True, "message": "Location Updated"})    

# ========== REQUEST VIEWS ==========

class OperatorRequestListView(APIView):
    """View incoming requests"""
    permission_classes = [IsOperator]
    
    def get(self, request):
        requests = Request.objects.filter(operator_id=request.user['id'])
        serializer = RequestSerializer(requests, many=True)
        return Response({'success': True, 'data': serializer.data})


class OperatorRequestActionView(APIView):
    """Accept or reject a request"""
    permission_classes = [IsOperator]
    
    def put(self, request, request_id):
        try:
            operator_obj = VanOperator.objects.get(operator_id=request.user['id'])
            
            # Find the specific request assigned to this operator
            req = Request.objects.get(request_id=request_id, operator=operator_obj)
            
            action = request.data.get('action')  # 'accept' or 'reject'
            
            if action == 'accept':
                req.request_status = 1  # Accepted

                ### instead of raw IDs. This ensures data integrity.
                Booking.objects.create(
                    request=req,
                    operator=operator_obj,
                    booking_status=0
                )
                message = 'Request Accepted'
            
            elif action == 'reject':
                req.request_status = 2  # Rejected
                message = 'Request Aejected'
            else:
                return Response({'success': False, 'message': 'Action Must Be Accept Or Reject'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            req.save()
            return Response({'success': True, 'message': message})
            
        except Request.DoesNotExist:
            return Response({'success': False, 'message': 'Request not found'}, 
                          status=status.HTTP_404_NOT_FOUND)
        except VanOperator.DoesNotExist:
             return Response({'success': False, 'message': 'Operator Profile Error'}, 
                          status=status.HTTP_404_NOT_FOUND)


# ========== CHARGING VIEWS ==========

class OperatorChargingView(APIView):
    """Start Or Complete Charging"""
    permission_classes = [IsOperator]
    
    def put(self, request, booking_id):
        try:
            booking = Booking.objects.get(booking_id=booking_id, operator_id=request.user['id'])
            action = request.data.get('action')  # 'start' or 'complete'
            
            if action == 'start':
                booking.booking_status = 1  # Started
                booking.start_time = timezone.now()
                message = 'Charging Started'
            elif action == 'complete':
                booking.booking_status = 2  # Completed
                booking.end_time = timezone.now()
                # Also mark request as completed
                try:
                    req = Request.objects.get(request_id=booking.request_id)
                    req.request_status = 3  # Completed
                    req.save()
                except Request.DoesNotExist:
                    pass
                message = 'Charging completed'
            else:
                return Response({'success': False, 'message': 'Action must be start or complete'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            booking.save()
            return Response({'success': True, 'message': message})
        except Booking.DoesNotExist:
            return Response({'success': False, 'message': 'Booking not found'}, 
                          status=status.HTTP_404_NOT_FOUND)


class OperatorBookingHistoryView(APIView):
    permission_classes = [IsOperator]

    def get(self, request):
        bookings = Booking.objects.filter(
            operator_id=request.user['id']
        ).select_related(
            'request__user',
            'request__vehicle',
            'operator'
        )

        serializer = BookingSerializer(bookings, many=True)
        return Response({'success': True, 'data': serializer.data})


class OperatorPaymentHistoryView(APIView):
    """View payment history"""
    permission_classes = [IsOperator]
    
    def get(self, request):
        payments = Payment.objects.filter(operator_id=request.user['id'])
        serializer = PaymentSerializer(payments, many=True)
        return Response({'success': True, 'data': serializer.data})


class OperatorFeedbackHistoryView(APIView):
    """View feedback received"""
    permission_classes = [IsOperator]
    
    def get(self, request):
        feedbacks = Feedback.objects.filter(operator_id=request.user['id'])
        serializer = FeedbackSerializer(feedbacks, many=True)
        return Response({'success': True, 'data': serializer.data})


