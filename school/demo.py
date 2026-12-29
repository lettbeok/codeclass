from .models import Task, TestCase, Topic

THEORY = """\
## Вывод на экран

Команда `print()` показывает текст или число. Текст пишут в кавычках.

```python
print("Привет, мир!")
print(2 + 3)
```

Измените текст в кавычках и нажмите «Запустить».

## Переменные

Переменная хранит значение под выбранным именем.

```python
name = "Алия"
age = 13
print(name, age)
```

## Ввод данных

Команда `input()` читает строку, которую ввёл пользователь. Чтобы получить целое число, строку превращают в число командой `int()`.

```python
a = int(input())
b = int(input())
print(a + b)
```

> Каждый `input()` читает одну строку. Если чисел два, введите их на разных строках.
"""


def create_demo():
    topic = Topic.objects.create(title="Ввод и вывод данных", order=1, content=THEORY)

    def add(order, title, statement, tests, **extra):
        task = Task.objects.create(topic=topic, order=order, title=title, statement=statement, **extra)
        TestCase.objects.bulk_create([TestCase(task=task, stdin=i, expected=o, is_hidden=h) for i, o, h in tests])

    add(1, "Приветствие", "Прочитайте имя и выведите приветствие по образцу из примера.",
        [("Алия", "Привет, Алия!", False), ("Тимур", "Привет, Тимур!", True)])
    add(2, "Сумма двух чисел", "Даны два целых числа, каждое на своей строке. Выведите их сумму.",
        [("2\n3", "5", False), ("-4\n4", "0", True), ("1000\n1", "1001", True)])
    add(3, "Площадь и периметр",
        "Даны длина и ширина прямоугольника, целые числа на разных строках.\n\n"
        "Выведите в первой строке площадь, во второй периметр.",
        [("3\n4", "12\n14", False), ("5\n5", "25\n20", True), ("1\n10", "10\n22", True), ("7\n2", "14\n18", True)],
        kind=Task.GRADED,
        criteria="Программа читает оба числа: 2 балла\nВерная площадь: 3 балла\n"
                 "Верный периметр: 3 балла\nПонятные имена переменных: 2 балла")
