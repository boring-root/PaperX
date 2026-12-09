from django.urls import path
from admin_panel.views import AdminUsersAPI, AdminTradesAPI, AdminLeaderboardAPI, AdminUserActionAPI, AdminUserProfileAPI, AdminPlatformReportAPI, AdminUserAnalyticsAPI, AdminTradeAnalyticsAPI, AdminFeedbackAPI

urlpatterns = [
    path('users/', AdminUsersAPI.as_view(), name='api_admin_users'),
    path('users/<int:user_id>/action/', AdminUserActionAPI.as_view(), name='api_admin_user_action'),
    path('users/<int:user_id>/profile/', AdminUserProfileAPI.as_view(), name='api_admin_user_profile'),
    path('trades/', AdminTradesAPI.as_view(), name='api_admin_trades'),
    path('leaderboard/', AdminLeaderboardAPI.as_view(), name='api_admin_leaderboard'),
    path('report/', AdminPlatformReportAPI.as_view(), name='api_admin_report'),
    path('user-analytics/', AdminUserAnalyticsAPI.as_view(), name='api_admin_user_analytics'),
    path('trade-analytics/', AdminTradeAnalyticsAPI.as_view(), name='api_admin_trade_analytics'),
    path('feedbacks/', AdminFeedbackAPI.as_view(), name='api_admin_feedbacks'),
]
