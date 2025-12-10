from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('verify_otp/', views.verify_otp_view, name='verify_otp'),
    path('forecast/', views.forecast, name='forecast'),
    path('graphs/', views.model_graphs, name='model_graphs'),

    # Transaction URLs
    path('transactions/', views.transaction_list, name='transaction_list'),
    path('transactions/add/', views.add_transaction, name='add_transaction'),
    path('transactions/edit/<int:pk>/', views.edit_transaction, name='edit_transaction'),
    path('transactions/delete/<int:pk>/', views.delete_transaction, name='delete_transaction'),

    # Category URLs
    path('options/categories/', views.category_list, name='category_list'),
    path('options/categories/add/', views.category_create, name='category_add'),
    path('options/categories/edit/<int:pk>/', views.category_edit, name='category_edit'),
    path('options/categories/delete/<int:pk>/', views.category_delete, name='category_delete'),

    # Family Member URLs
    path('options/familymembers/', views.familymember_list, name='familymember_list'),
    path('options/familymembers/add/', views.familymember_create, name='familymember_add'),
    path('options/familymembers/edit/<int:pk>/', views.familymember_edit, name='familymember_edit'),
    path('options/familymembers/delete/<int:pk>/', views.familymember_delete, name='familymember_delete'),

    # Payment Method URLs
    path('options/paymentmethods/', views.paymentmethod_list, name='paymentmethod_list'),
    path('options/paymentmethods/add/', views.paymentmethod_create, name='paymentmethod_add'),
    path('options/paymentmethods/edit/<int:pk>/', views.paymentmethod_edit, name='paymentmethod_edit'),
    path('options/paymentmethods/delete/<int:pk>/', views.paymentmethod_delete, name='paymentmethod_delete'),

    # Transaction Type URLs
    path('options/transactiontypes/', views.transactiontype_list, name='transactiontype_list'),
    path('options/transactiontypes/add/', views.transactiontype_create, name='transactiontype_add'),
    path('options/transactiontypes/edit/<int:pk>/', views.transactiontype_edit, name='transactiontype_edit'),
    path('options/transactiontypes/delete/<int:pk>/', views.transactiontype_delete, name='transactiontype_delete'),

    path('api/get_balance/', views.get_balance, name='get_balance'),
    path('api/update_balance/', views.update_balance, name='update_balance'),

]
