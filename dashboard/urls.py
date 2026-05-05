from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.dashboard, name="home"),
    path("submit/", views.submit_transaction, name="submit_transaction"),
    path("accounts/<str:account_id>/", views.account_detail, name="account_detail"),
    path("alerts/", views.alert_queue, name="alert_queue"),
    path("alerts/<str:transaction_id>/status/", views.update_transaction_status, name="update_transaction_status"),
]
