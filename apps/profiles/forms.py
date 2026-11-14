from django import forms

from apps.skills.models import Skill, UserSkill
from .models import Profile


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=True, label="Nama depan")
    last_name = forms.CharField(max_length=150, required=False, label="Nama belakang")
    institution = forms.CharField(max_length=180, required=False, label="Institusi")
    field_of_study = forms.CharField(max_length=180, required=False, label="Program studi atau bidang")
    skill_names = forms.CharField(max_length=1000, required=False, label="Keterampilan", help_text="Pisahkan keterampilan dengan koma.")

    class Meta:
        model = Profile
        fields = ["bio", "interests", "location", "visibility", "is_available", "avatar"]
        labels = {"bio": "Tentang saya", "interests": "Minat", "location": "Lokasi", "visibility": "Visibilitas profil", "is_available": "Tersedia untuk kolaborasi", "avatar": "Foto profil"}
        widgets = {"bio": forms.Textarea(attrs={"rows": 4}), "interests": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)
        self.fields["first_name"].initial = self.user.first_name
        self.fields["last_name"].initial = self.user.last_name
        self.fields["institution"].initial = self.user.institution
        self.fields["field_of_study"].initial = self.user.field_of_study
        self.fields["skill_names"].initial = ", ".join(UserSkill.objects.filter(user=self.user).select_related("skill").values_list("skill__name", flat=True))

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if commit:
            self.user.first_name = self.cleaned_data["first_name"]
            self.user.last_name = self.cleaned_data["last_name"]
            self.user.institution = self.cleaned_data["institution"]
            self.user.field_of_study = self.cleaned_data["field_of_study"]
            self.user.save(update_fields=["first_name", "last_name", "institution", "field_of_study"])
            selected = []
            seen = set()
            for raw_name in self.cleaned_data["skill_names"].split(","):
                name = " ".join(raw_name.split())
                normalized = name.casefold()
                if name and normalized not in seen:
                    skill, _ = Skill.objects.get_or_create(normalized_name=normalized, defaults={"name": name})
                    selected.append(skill)
                    seen.add(normalized)
            UserSkill.objects.filter(user=self.user).exclude(skill__in=selected).delete()
            for skill in selected:
                UserSkill.objects.get_or_create(user=self.user, skill=skill)
        return profile

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar and avatar.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Foto profil maksimal berukuran 5 MB.")
        return avatar
