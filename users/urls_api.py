from django.urls import path
from users.views import LoginAPI, RegisterAPI, SubmitFeedbackAPI

urlpatterns = [
    path('register/', RegisterAPI.as_view(), name='api_register'),
    path('login/', LoginAPI.as_view(), name='api_login'),
    path('feedback/', SubmitFeedbackAPI.as_view(), name='api_submit_feedback'),
]
