from django.urls import path
from finance.views import *

urlpatterns = [
    path('register/', register_view, name="register"),
    path('', dashboard_view, name="dashboard"),
    path('transaction/add/', transaction_create, name='transaction_add'),
    path('transactions/', transaction_list, name='transaction_list'),
    path('transaction/edit/<int:pk>/', transaction_update, name='transaction_edit'),
    path('transaction/delete/<int:pk>/', transaction_delete, name='transaction_delete'),
    path('goal/add/', goal_create, name='goal_add'),
    path('generate-report/', export_transactions, name='export_transactions'),
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),
   
]