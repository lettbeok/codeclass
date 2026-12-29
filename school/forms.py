from django import forms

from .models import SchoolClass, Student, Task, TestCase, Topic, Work


class ClassForm(forms.ModelForm):
    class Meta:
        model = SchoolClass
        fields = ["name"]


class StudentForm(forms.ModelForm):
    pin = forms.RegexField(r"^[0-9]{4}$", label="ПИН-код", error_messages={"invalid": "ПИН-код: ровно 4 цифры."})

    class Meta:
        model = Student
        fields = ["last_name", "first_name", "school_class", "pin"]


class TopicForm(forms.ModelForm):
    class Meta:
        model = Topic
        fields = ["title", "order", "content", "classes", "is_published"]
        widgets = {"content": forms.Textarea(attrs={"rows": 22, "class": "mono"}),
                   "classes": forms.CheckboxSelectMultiple}


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "kind", "order", "statement", "starter_code", "criteria", "is_published"]
        widgets = {"statement": forms.Textarea(attrs={"rows": 8}),
                   "starter_code": forms.Textarea(attrs={"rows": 5, "class": "mono", "spellcheck": "false"}),
                   "criteria": forms.Textarea(attrs={"rows": 5})}


class TestForm(forms.ModelForm):
    class Meta:
        model = TestCase
        fields = ["stdin", "expected", "is_hidden"]
        widgets = {"stdin": forms.Textarea(attrs={"rows": 3, "class": "mono", "spellcheck": "false"}),
                   "expected": forms.Textarea(attrs={"rows": 3, "class": "mono", "spellcheck": "false"})}
        field_classes = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("stdin", "expected"):
            self.fields[name].strip = False


TestFormSet = forms.inlineformset_factory(Task, TestCase, form=TestForm, extra=0, can_delete=True)


class ReviewForm(forms.ModelForm):
    teacher_score = forms.IntegerField(label="Балл", min_value=1, max_value=10)

    class Meta:
        model = Work
        fields = ["teacher_score", "comment"]
        widgets = {"comment": forms.Textarea(attrs={"rows": 4})}
