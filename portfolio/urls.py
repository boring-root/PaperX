from django.urls import path
from portfolio.views import DashboardSummaryAPI, PortfolioAPI, PortfolioHistoryAPI

urlpatterns = [
    path('', PortfolioAPI.as_view(), name='api_portfolio'),
    path('summary/', DashboardSummaryAPI.as_view(), name='api_dashboard_summary'),
    path('history/', PortfolioHistoryAPI.as_view(), name='api_portfolio_history'),
]
