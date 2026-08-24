from django.shortcuts import render

# Create your views here.
from django.shortcuts import render




def forgot_password(request):
    return render(request, "accounts/forgot_password.html")


def reset_password(request, uidb64, token):
    return render(request, "accounts/reset_password.html")


def profile(request):
    return render(request, "accounts/profile.html")


def change_password(request):
    return render(request, "accounts/change_password.html")



from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User

from .forms import RegisterForm
from .models import UserProfile
def register_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard_home")

    if request.method == "POST":

        form = RegisterForm(request.POST)

        if form.is_valid():

            user = form.save()

            profile = UserProfile.objects.get(user=user)

            profile.mobile = form.cleaned_data["mobile"]

            profile.save()

            messages.success(request, "Registration Successful.")

            return redirect("login")

    else:

        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})
def login_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard_home")

    if request.method == "POST":

        username = request.POST.get("username")

        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user:

            login(request, user)

            return redirect("dashboard_home")

        else:

            messages.error(request, "Invalid Username or Password")

    return render(request, "accounts/login.html")
def logout_view(request):

    logout(request)

    return redirect("login")
@login_required
def profile(request):

    profile = UserProfile.objects.get(user=request.user)

    return render(
        request,
        "accounts/profile.html",
        {
            "profile": profile
        }
    )

@login_required
def change_password(request):

    return render(
        request,
        "accounts/change_password.html"
    )
    
def forgot_password(request):

    return render(
        request,
        "accounts/forgot_password.html"
    )

def reset_password(request, uidb64, token):

    return render(
        request,
        "accounts/reset_password.html"
    )