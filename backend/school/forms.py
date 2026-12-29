from django import forms
from django.contrib.auth.forms import BaseUserCreationForm

from .models import SchoolClass, Student, Task, Teacher, TestCase, Topic, Work


class TeacherForm(BaseUserCreationForm):
    class Meta:
        model = Teacher
        fields = ["last_name", "first_name", "username"]


class ClassForm(forms.ModelForm):
    class Meta:
        model = SchoolClass
        fields = ["name"]
        error_messages = {"name": {"unique": "Такой класс уже есть."}}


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
        fields = ["title", "kind", "order", "statement", "starter_code", "criteria", "max_score", "is_published"]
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
    class Meta:
        model = Work
        fields = ["teacher_score", "comment"]
        widgets = {"comment": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher_score"] = forms.IntegerField(label="Балл", min_value=1, max_value=self.instance.max_score)


def build_test_formset(tests, task):
    """Набор тестов из JSON: [{"id", "stdin", "expected", "is_hidden", "delete"}].
    Существующие тесты (с id) должны идти раньше новых, так их и присылает фронтенд."""
    tests = [t for t in tests if isinstance(t, dict)] if isinstance(tests, list) else []
    tests.sort(key=lambda t: not t.get("id"))
    data = {"tests-TOTAL_FORMS": len(tests), "tests-INITIAL_FORMS": sum(bool(t.get("id")) for t in tests)}
    for i, test in enumerate(tests):
        for name in ("id", "stdin", "expected", "is_hidden"):
            data[f"tests-{i}-{name}"] = test.get(name)
        data[f"tests-{i}-DELETE"] = test.get("delete")
    return TestFormSet(data, instance=task, prefix="tests")
