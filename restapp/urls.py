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

    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]
