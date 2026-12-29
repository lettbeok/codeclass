from django import forms
from django.contrib.auth.forms import BaseUserCreationForm

from .access import available
from .models import SchoolClass, Student, Teacher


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
