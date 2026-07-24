from django.db import models

# Create your models here.
class Trips(models.Model):
    place_name=models.TextField()
    date=models.DateField()