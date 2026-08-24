from django import forms

from django.contrib.auth.models import User

from django.contrib.auth.forms import UserCreationForm


class RegisterForm(UserCreationForm):

    email=forms.EmailField()

    first_name=forms.CharField()

    last_name=forms.CharField()

    mobile=forms.CharField(max_length=15)

    class Meta:

        model=User

        fields=[

            "first_name",

            "last_name",

            "username",

            "email",

            "mobile",

            "password1",

            "password2"

        ]