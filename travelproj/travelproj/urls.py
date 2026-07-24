"""
URL configuration for travelproj project.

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
from django.shortcuts import redirect
from itinerary import views

def root_redirect(request):
    if request.user.is_authenticated:
        return redirect('home')
    return redirect('login_page')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', root_redirect, name="root"),
    path('home/', views.home, name="home"),
    path('input_page/', views.input, name="input_page"),
    path("output_page/", views.input, name="output_page"),
    path('login/', views.login_page, name="login_page"),
    path('register/', views.register_page, name="register_page"),
    path('logout/', views.logout_page, name="logout_page"),
]
