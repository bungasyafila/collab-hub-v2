from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()


class ManagedAccountForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "role", "institution", "field_of_study", "is_active"]
        labels = {
            "first_name": "Nama depan",
            "last_name": "Nama belakang",
            "email": "Email",
            "role": "Peran aplikasi",
            "institution": "Institusi",
            "field_of_study": "Program studi atau bidang",
            "is_active": "Akun aktif",
        }
        widgets = {"is_active": forms.CheckboxInput()}

    def __init__(self, *args, current_admin=None, **kwargs):
        self.current_admin = current_admin
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError("Email tersebut sudah digunakan akun lain.")
        return email

    def clean_is_active(self):
        is_active = self.cleaned_data["is_active"]
        if self.instance.pk == getattr(self.current_admin, "pk", None) and not is_active:
            raise ValidationError("Akun administrator yang sedang digunakan tidak dapat dinonaktifkan dari halaman ini.")
        if self.instance.is_superuser and not is_active:
            remaining = User.objects.filter(is_superuser=True, is_active=True).exclude(pk=self.instance.pk).exists()
            if not remaining:
                raise ValidationError("Setidaknya satu akun superuser aktif harus dipertahankan.")
        return is_active
