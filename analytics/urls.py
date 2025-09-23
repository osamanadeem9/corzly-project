from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("api/revenue/", views.RevenueAPIView.as_view(), name="api-revenue"),
    path(
        "api/maintenance/", views.MaintenanceAPIView.as_view(), name="api-maintenance"
    ),
    path("api/reviews/", views.ReviewsAPIView.as_view(), name="api-reviews"),
    path("api/leadtime/", views.LeadTimeAPIView.as_view(), name="api-leadtime"),
]
