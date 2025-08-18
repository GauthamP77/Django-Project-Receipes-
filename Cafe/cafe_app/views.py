from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from .models import *

# Create your views here.
def home(request):
    
    return render(request,'home.html')

def menu(request):
    if request.method == "POST":
        data=request.POST
        
        dish_name=data.get('dish_name')
        dish_description=data.get('dish_description')
        price=data.get('price')
        
        Menu.objects.create(
            dish_name= dish_name,
            dish_description=dish_description,
            price= price,
        )
        return redirect('/menu/')
    menu_items=Menu.objects.all()
    
    return render(request,'menu.html',{"menu":  menu_items})

def add_to_order(request, dish_id):
    dish = get_object_or_404(Menu, id=dish_id)
    # For simplicity, just add one quantity
    
    # Check if item already in order, else create new
    order_item, created = OrderItem.objects.get_or_create(dish=dish)
    if not created:
        order_item.quantity += 1
        order_item.save()
    return redirect('orders')  # Redirect to the orders page to show the cart

def orders_view(request):
    order_items = OrderItem.objects.all()
    for item in order_items:
        item.subtotal = item.dish.price * item.quantity
    total = sum(item.subtotal for item in order_items)
    return render(request, "orders.html", {"order_items": order_items, "total": total})

def update_order(request, item_id):
    if request.method == "POST":
        order_item = get_object_or_404(OrderItem, id=item_id)
        try:
            qty = int(request.POST.get("quantity"))
            if qty > 0:
                order_item.quantity = qty
                order_item.save()
        except (TypeError, ValueError):
            pass  # ignore invalid inputs
    return redirect("orders")  # back to orders page

def is_kitchen_staff(user):
    return user.groups.filter(name='Kitchen').exists() or user.is_staff

@login_required
@user_passes_test(is_kitchen_staff)
def kitchen_view(request):
    orders = OrderItem.objects.all().order_by('-id')
    return render(request, "kitchen.html", {"orders": orders})

@require_POST
@login_required
@user_passes_test(is_kitchen_staff)
def kitchen_order_done(request, order_id):
    order = get_object_or_404(OrderItem, id=order_id)
    order.status = "Done"
    order.save()
    return redirect("kitchen")