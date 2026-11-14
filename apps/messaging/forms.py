from django import forms

from .models import Message
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from .models import ConversationMember

User = get_user_model()


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["content"]
        widgets = {"content": forms.Textarea(attrs={"rows": 2, "maxlength": 4000, "placeholder": "Tulis pesan..."})}


class GroupConversationForm(forms.Form):
    title = forms.CharField(max_length=180, required=False, label="Nama grup")
    members = forms.ModelMultipleChoiceField(queryset=User.objects.none(), widget=forms.SelectMultiple(attrs={"size": 8}), label="Anggota")

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["members"].queryset = User.objects.exclude(pk=user.pk).filter(profile__visibility__in=["public", "members"]).order_by("first_name", "username")

    def clean_members(self):
        members = self.cleaned_data["members"]
        if not 1 <= members.count() <= 20:
            raise ValidationError("Pilih satu sampai dua puluh anggota lainnya.")
        return members
