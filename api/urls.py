"""
URL configuration for ChargeNow API.
"""
from django.urls import path
from .views.auth_views import LoginView, UserRegisterView, OperatorRegisterView , SendOTPView, VerifyOTPView, ResetPasswordView
from .views.user_views import (
    UserProfileView,
    UserVehicleListView, UserVehicleDetailView,
    UserRequestListView, UserRequestDetailView,
    NearbyOperatorsView,UserBookingListView,
    UserPaymentView,UserFeedbackView,BatteryHealthCheckView,
)
from .views.operator_views import (
    OperatorProfileView, OperatorStatusView,
    OperatorVanView,OperatorVanLocationUpdateView,
    OperatorRequestListView, OperatorRequestActionView,
    OperatorChargingView,
    OperatorBookingHistoryView, OperatorPaymentHistoryView, OperatorFeedbackHistoryView
)

urlpatterns = [
    #  AUTH ENDPOINTS 
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/user/register/', UserRegisterView.as_view(), name='user-register'),
    path('auth/operator/register/', OperatorRegisterView.as_view(), name='operator-register'),
    path("auth/send-otp/", SendOTPView.as_view()),
    path("auth/verify-otp/", VerifyOTPView.as_view()),
    path("auth/reset-password/", ResetPasswordView.as_view()),

    # path('auth/forgot-password/', ForgotPasswordView.as_view()),
    # path('user/vehicles/', UserVehicleListView.as_view(), name='user-vehicles'),
    # path('user/vehicles/<int:vehicle_id>/', UserVehicleDetailView.as_view(), name='user-vehicle-detail'),
    
    #path('', RedirectView.as_view(url='/admin-dashboard/', permanent=False)),
    path('user/profile/', UserProfileView.as_view(), name='user-profile'),
    # Vehicles
    path('user/vehicles/', UserVehicleListView.as_view(), name='user-vehicles'),
    path('user/vehicles/<int:vehicle_id>/', UserVehicleDetailView.as_view(), name='user-vehicle-detail'),
    # Requests
    path('user/nearby-operators/', NearbyOperatorsView.as_view()),
    path('user/requests/', UserRequestListView.as_view(), name='user-requests'),
    path('user/requests/<int:request_id>/', UserRequestDetailView.as_view(), name='user-request-detail'),
    # Bookings
    path('user/bookings/', UserBookingListView.as_view(), name='user-bookings'),
    # Payments
    path('user/payments/', UserPaymentView.as_view(), name='user-payments'),
    # Feedback
    path('user/feedback/', UserFeedbackView.as_view(), name='user-feedback'),
    path('user/battery-health/', BatteryHealthCheckView.as_view(),name='battery-health'),
    
    # ========== OPERATOR ENDPOINTS ==========
    path('operator/profile/', OperatorProfileView.as_view(), name='operator-profile'),
    path('operator/status/', OperatorStatusView.as_view(), name='operator-status'),
    path('operator/van/', OperatorVanView.as_view(), name='operator-van'),
    path('operator/van/update-location/',OperatorVanLocationUpdateView.as_view(), name='operator-van-update-location'),
    # Requests
    path('operator/requests/', OperatorRequestListView.as_view(), name='operator-requests'),
    path('operator/requests/<int:request_id>/', OperatorRequestActionView.as_view(), name='operator-request-action'),
    # Charging
    path('operator/charging/<int:booking_id>/', OperatorChargingView.as_view(), name='operator-charging'),
    # History
    path('operator/bookings/', OperatorBookingHistoryView.as_view(), name='operator-bookings'),
    path('operator/payments/', OperatorPaymentHistoryView.as_view(), name='operator-payments'),
    path('operator/feedback/', OperatorFeedbackHistoryView.as_view(), name='operator-feedback'),


]
