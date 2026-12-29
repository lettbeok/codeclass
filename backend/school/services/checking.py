"""Сравнение вывода программы с ожидаемым. Ожидаемый вывод скрытых тестов в браузер не отправляется."""


def normalize(text):
    lines = [line.rstrip() for line in str(text).replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def compare(tests, outputs, reveal=False):
    """outputs: {id теста: {"out": вывод, "error": текст ошибки}}. Возвращает список результатов.
    reveal: показать данные скрытых тестов (только учителю)."""
    if not isinstance(outputs, dict):
        outputs = {}
    results = []
    for number, test in enumerate(tests, 1):
        got = outputs.get(str(test.id)) or {}
        if not isinstance(got, dict):
            got = {}
        out, error = str(got.get("out", ""))[:20000], str(got.get("error", ""))[:3000]
        ok = bool(got) and not error and normalize(out) == normalize(test.expected)
        item = {"number": number, "ok": ok, "hidden": test.is_hidden, "shown": reveal or not test.is_hidden}
        if reveal or not test.is_hidden:
            item.update(stdin=test.stdin, expected=test.expected, out=out, error=error)
        results.append(item)
    return results
