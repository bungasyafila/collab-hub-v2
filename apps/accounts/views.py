from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.views import View

from .forms import LoginForm, SignUpForm


class SignInView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm


class SignOutView(LogoutView):
    http_method_names = ["post", "options"]


class SignUpView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect("home")
        return render(request, "accounts/register.html", {"form": SignUpForm()})

    def post(self, request):
        if request.user.is_authenticated:
            return redirect("home")
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Akun berhasil dibuat. Lengkapi profilmu untuk mulai berkolaborasi.")
            return redirect("profile")
        return render(request, "accounts/register.html", {"form": form})
