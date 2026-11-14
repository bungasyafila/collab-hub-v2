from django import forms

from .models import Comment, Post


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["post_type", "content", "image"]
        widgets = {"content": forms.Textarea(attrs={"rows": 4, "maxlength": 5000})}

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Gambar maksimal berukuran 5 MB.")
        return image


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["content"]
        widgets = {"content": forms.TextInput(attrs={"placeholder": "Tulis komentar...", "maxlength": 2000})}
