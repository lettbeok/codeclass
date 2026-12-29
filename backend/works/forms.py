from django import forms

from .models import Work


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Work
        fields = ["teacher_score", "comment"]
        widgets = {"comment": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher_score"] = forms.IntegerField(label="Балл", min_value=1, max_value=self.instance.max_score)
