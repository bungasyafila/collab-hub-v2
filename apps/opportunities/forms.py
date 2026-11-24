from django import forms

from apps.skills.models import Skill
from .models import Opportunity, OpportunitySkillRequirement


class OpportunityForm(forms.ModelForm):
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.order_by("name"),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "skill-requirements-picker"}),
        label="Keterampilan yang dibutuhkan",
        help_text="Pilih satu atau beberapa keterampilan yang diperlukan.",
    )

    class Meta:
        model = Opportunity
        fields = ["title", "category", "organization", "location", "summary", "description", "eligibility", "benefits", "funding_amount", "deadline", "source_name", "source_url", "status"]
        widgets = {"description": forms.Textarea(attrs={"rows": 6}), "benefits": forms.Textarea(attrs={"rows": 3}), "deadline": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["skills"].initial = self.instance.skills.all()

    def save(self, commit=True):
        opportunity = super().save(commit=commit)
        if commit:
            self.sync_skills(opportunity)
        return opportunity

    def sync_skills(self, opportunity):
        selected = self.cleaned_data["skills"]
        OpportunitySkillRequirement.objects.filter(opportunity=opportunity).exclude(skill__in=selected).delete()
        for skill in selected:
            OpportunitySkillRequirement.objects.get_or_create(opportunity=opportunity, skill=skill)


class ApplicationForm(forms.Form):
    message = forms.CharField(max_length=1200, required=False, label="Pesan pengantar", widget=forms.Textarea(attrs={"rows": 4}))
