from django import forms
from django.contrib.auth import get_user_model

from apps.skills.models import Skill
from apps.opportunities.models import Opportunity
from .models import Project, ProjectSkillRequirement, Task

User = get_user_model()


class ProjectForm(forms.ModelForm):
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.order_by("name"),
        required=False,
        label="Keahlian yang dibutuhkan",
        help_text="Pilih satu atau beberapa keahlian untuk inisiatif ini.",
        widget=forms.CheckboxSelectMultiple(attrs={"class": "skill-requirements-picker"}),
    )

    class Meta:
        model = Project
        fields = ["title", "category", "description", "team_needs", "funding_opportunity", "status", "visibility", "max_members", "deadline"]
        widgets = {"description": forms.Textarea(attrs={"rows": 5}), "team_needs": forms.Textarea(attrs={"rows": 3}), "deadline": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["funding_opportunity"].queryset = Opportunity.objects.order_by("title")
        self.fields["funding_opportunity"].required = False
        self.fields["funding_opportunity"].label = "Peluang Akademik sumber pendanaan (opsional)"
        self.fields["funding_opportunity"].help_text = "Hubungkan proyek dengan peluang pendanaan yang relevan jika tersedia."
        if self.instance.pk:
            self.fields["skills"].initial = self.instance.skills.all()

    def clean_max_members(self):
        value = self.cleaned_data["max_members"]
        if value is not None and value < 2:
            raise forms.ValidationError("Kapasitas tim minimal dua orang.")
        return value

    def sync_skills(self, project):
        selected = self.cleaned_data["skills"]
        ProjectSkillRequirement.objects.filter(project=project).exclude(skill__in=selected).delete()
        for skill in selected:
            ProjectSkillRequirement.objects.get_or_create(project=project, skill=skill)


class JoinRequestForm(forms.Form):
    message = forms.CharField(max_length=1200, required=False, label="Pesan pengantar", widget=forms.Textarea(attrs={"rows": 3}))


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description", "assignee", "status", "due_date"]
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assignee"].queryset = User.objects.filter(project_memberships__project=project).distinct()
