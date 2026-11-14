from django import forms

from .models import ImportBatch
from .services import MAX_CSV_BYTES


class CSVImportForm(forms.Form):
    target = forms.ChoiceField(choices=ImportBatch.Target.choices, label="Jenis data")
    csv_file = forms.FileField(label="File CSV")

    def clean_csv_file(self):
        uploaded = self.cleaned_data["csv_file"]
        if not uploaded.name.lower().endswith(".csv"):
            raise forms.ValidationError("Pilih file dengan ekstensi .csv.")
        if uploaded.size > MAX_CSV_BYTES:
            raise forms.ValidationError("Ukuran file maksimal 5 MB.")
        return uploaded
