from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):

    ROLE_CHOICES = (

        ("admin","Admin"),

        ("editor","Editor"),

        ("volunteer","Volunteer"),

        ("operator","Operator"),

    )

    user=models.OneToOneField(User,on_delete=models.CASCADE)

    mobile=models.CharField(max_length=15)

    profile=models.ImageField(upload_to="profiles/",blank=True)

    role=models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="operator"
    )

    created=models.DateTimeField(auto_now_add=True)

    def __str__(self):

        return self.user.username