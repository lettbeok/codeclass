from django import forms
from django.contrib.auth.forms import BaseUserCreationForm
from django.db.models import Q

from .models import SchoolClass, Student, Task, Teacher, TestCase, Topic, Work
from .selectors.access import available


class TeacherForm(BaseUserCreationForm):
    class Meta:
        model = Teacher
        fields = ["last_name", "first_name", "username"]


class ClassForm(forms.Form):
    """Новый класс: цифра и буква."""
    grade = forms.TypedChoiceField(coerce=int, choices=[(g, g) for g in SchoolClass.GRADES])
    letter = forms.ChoiceField(choices=[(x, x) for x in SchoolClass.LETTERS])

    def clean(self):
        data = super().clean()
        if not self.errors:
            self.instance = SchoolClass(name=f"{data['grade']}{data['letter']}")
            self.instance.validate_constraints()
        return data

    def save(self):
        self.instance.save()
        return self.instance


class NewStudentForm(forms.ModelForm):
    """Новый ученик: только фамилия и имя, ПИН-код придумает сайт."""
    class Meta:
        model = Student
        fields = ["last_name", "first_name"]

    def clean(self):
        data = super().clean()
        name = (data.get("last_name", "").lower(), data.get("first_name", "").lower())
        # Сравниваем в Python: SQLite не умеет сравнивать русские буквы без учёта регистра.
        if name in {(s.last_name.lower(), s.first_name.lower())
                    for s in self.instance.school_class.students.filter(archived_at=None)}:
            raise forms.ValidationError("Такой ученик уже есть в этом классе.")
        return data


class StudentForm(forms.ModelForm):
    pin = forms.RegexField(r"^[0-9]{4}$", label="ПИН-код", error_messages={"invalid": "ПИН-код: ровно 4 цифры."})

    class Meta:
        model = Student
        fields = ["last_name", "first_name", "school_class", "pin"]

    def __init__(self, *args, teacher, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["school_class"].queryset = available(SchoolClass.active(), teacher)

    def _get_validation_exclusions(self):
        # Условие уникальности зависит от archived_at. Поля нет в форме, и без этого Django пропустит проверку.
        return super()._get_validation_exclusions() - {"archived_at"}


def form_classes(topic):
    """Классы, которые можно отметить у темы. Уже отмеченный архивный остаётся, иначе он незаметно пропадёт."""
    query = Q(archived_at=None)
    if topic.pk:
        query |= Q(pk__in=topic.classes.all())
    return SchoolClass.objects.filter(query)


class TopicForm(forms.ModelForm):
    class Meta:
        model = Topic
        fields = ["title", "order", "content", "classes", "is_published"]
        widgets = {"content": forms.Textarea(attrs={"rows": 22, "class": "mono"}),
                   "classes": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["classes"].queryset = form_classes(self.instance)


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
