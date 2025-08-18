"""
URL configuration for Cafe project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from cafe_app import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('',views.home,name="home"),
    path('menu/',views.menu,name="menu"),
    path('add-to-order/<int:dish_id>/', views.add_to_order, name='add_to_order'),
    path('orders/', views.orders_view, name='orders'),
    path("update-order/<int:item_id>/", views.update_order, name="update_order"),
    path('kitchen/', views.kitchen_view, name='kitchen'),
    path('kitchen/order-done/<int:order_id>/', views.kitchen_order_done, name='kitchen_order_done'),

    
]
