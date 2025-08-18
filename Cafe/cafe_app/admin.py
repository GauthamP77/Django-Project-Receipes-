from django.contrib import admin
from .models import *

# Register your models here.
@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ('dish_name', 'price')  # columns shown in list page
    search_fields = ('dish_name', 'dish_description')  # search bar
    list_filter = ('price',)  # filter sidebar