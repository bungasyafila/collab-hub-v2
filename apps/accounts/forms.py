from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .models import User


class SignUpForm(forms.ModelForm):
    password1 = forms.CharField(label="Kata sandi", widget=forms.PasswordInput, strip=False)
    password2 = forms.CharField(label="Ulangi kata sandi", widget=forms.PasswordInput, strip=False)

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "role", "institution", "field_of_study"]
        labels = {"username": "Nama pengguna", "email": "Email", "first_name": "Nama depan", "last_name": "Nama belakang", "role": "Peran", "institution": "Institusi", "field_of_study": "Program studi atau bidang"}

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Email tersebut sudah digunakan.")
        return email

    def clean(self):
        cleaned = super().clean()
        password1, password2 = cleaned.get("password1"), cleaned.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error("password2", "Kata sandi tidak sama.")
        if password1:
            candidate = User(username=cleaned.get("username", ""), email=cleaned.get("email", ""), first_name=cleaned.get("first_name", ""), last_name=cleaned.get("last_name", ""))
            try:
                password_validation.validate_password(password1, candidate)
            except ValidationError as error:
                self.add_error("password1", error)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Nama pengguna", widget=forms.TextInput(attrs={"autofocus": True}))
    password = forms.CharField(label="Kata sandi", strip=False, widget=forms.PasswordInput)

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_demo:
            raise ValidationError("Akun data demo tidak dapat digunakan untuk masuk.")
