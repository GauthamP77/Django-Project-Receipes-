from django.db import models

# Create your models here.
class Menu(models.Model):
    dish_name=models.CharField(max_length=100)
    dish_description=models.TextField()
    price=models.DecimalField(max_digits=5,decimal_places=2)
    
class OrderItem(models.Model):
    dish = models.ForeignKey(Menu, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    # optionally relate to a User or session:
    # user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    # or session_key = models.CharField(max_length=40, null=True, blank=True)

    def __str__(self):
        return f'{self.dish.dish_name} x {self.quantity}'