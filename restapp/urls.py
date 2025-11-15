from django.contrib import admin
from django.urls import path
from . import views 

urlpatterns = [
    path('', views.home, name='home'), 
    path('item/', views.item_view, name='item'),
    path('waiter/', views.waiter_view, name='waiter'),
    
    path('kot/create/', views.kot_create, name='kot_create'),
    path('kot/', views.kot_list, name='kot_list'),
    path("kots/<int:pk>/update/", views.kot_update, name="kot_update"),
    path("kots/<int:pk>/delete/", views.kot_delete, name="kot_delete"),
    
    path("sale/new/", views.sale_form, name="sale_form"),
    path("sale/<int:billno>/edit/", views.sale_form, name="update_sale"),
    path("sale/save/", views.save_sale, name="save_sale"),
    path("sale/bill/<int:billno>/", views.sale_bill, name="sale_bill"),
    path('get_table_items/', views.get_table_items, name='get_table_items'),
    path("sale-report/", views.sale_report, name="sale_report"),
    path('reports/sales/summary/', views.sale_summary, name='sale_summary'),
    path('reports/sales/summary/pdf/', views.sale_summary_pdf, name='sale_summary_pdf'),
    path('reports/sales/details/', views.sale_details_report, name='sale_details'),
    path('reports/sales/details/pdf/', views.sale_details_pdf, name='sale_details_pdf'),
    
    path('utility/admin-login/', views.admin_login, name='admin_login'),
    path("utility/change-password/", views.admin_change_password_view, name="admin_change_password"),
    path('utility/delete-old-records/', views.delete_old_records, name='delete_old_records'),
    
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]
