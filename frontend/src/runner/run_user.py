# Выполняется в браузере ученика внутри Pyodide.
import sys, io, builtins, traceback, linecache

LIMIT = 100_000

class OutputLimit(BaseException):
    pass

class Out(io.TextIOBase):
    def __init__(self):
        self.parts, self.size = [], 0
    def writable(self):
        return True
    def write(self, s):
        self.parts.append(s)
        self.size += len(s)
        if self.size > LIMIT:
            raise OutputLimit
        return len(s)
    def text(self):
        return "".join(self.parts)[:LIMIT]

HINTS = {
    "SyntaxError": "ошибка в записи команды: проверьте скобки, кавычки и двоеточия",
    "IndentationError": "ошибка в отступах: проверьте пробелы в начале строки",
    "TabError": "в отступах смешаны табуляция и пробелы",
    "NameError": "такое имя не найдено: проверьте, нет ли опечатки и создана ли переменная",
    "TypeError": "операция не подходит для этого типа данных: возможно, нужен int() или str()",
    "ValueError": "неподходящее значение: например, int() получил текст, а не число",
    "ZeroDivisionError": "деление на ноль",
    "IndexError": "нет элемента с таким номером",
    "KeyError": "в словаре нет такого ключа",
    "AttributeError": "у этого объекта нет такой команды или свойства",
    "ModuleNotFoundError": "такой модуль недоступен на этом сайте",
    "RecursionError": "функция вызывает саму себя слишком много раз",
    "EOFError": "программе не хватило входных данных: input() вызван больше раз, чем введено строк",
}

def run_user(code, stdin, echo):
    out, error = Out(), ""
    old = sys.stdout, sys.stderr, sys.stdin, builtins.input
    sys.stdout = sys.stderr = out
    sys.stdin = io.StringIO(stdin.replace("\r\n", "\n"))   # тесты из старых форм сохранены с \r\n
    def read_line(prompt=""):
        if echo:
            out.write(str(prompt))
        line = sys.stdin.readline()
        if not line:
            raise EOFError("EOF when reading a line")
        line = line.rstrip("\n")
        if echo:
            out.write(line + "\n")
        return line
    builtins.input = read_line
    linecache.cache["main.py"] = (len(code), None, [l + "\n" for l in code.split("\n")], "main.py")
    try:
        exec(compile(code, "main.py", "exec"), {"__name__": "__main__", "__builtins__": builtins})
    except SystemExit:
        pass
    except OutputLimit:
        error = "Программа вывела слишком много текста и была остановлена. Возможно, цикл не заканчивается."
    except BaseException as e:
        tb = e.__traceback__
        while tb and tb.tb_frame.f_code.co_filename != "main.py":
            tb = tb.tb_next
        lines = [f.lineno for f in traceback.extract_tb(tb) if f.filename == "main.py"]
        line = e.lineno if isinstance(e, SyntaxError) else (lines[-1] if lines else None)
        name = type(e).__name__
        hint = next((HINTS[c.__name__] for c in type(e).__mro__ if c.__name__ in HINTS), "")
        head = (f"Строка {line}: " if line else "") + name + (f" ({hint})" if hint else "")
        error = head + "\n\n" + "".join(traceback.format_exception(type(e), e, tb, limit=8)).strip()
    finally:
        sys.stdout, sys.stderr, sys.stdin, builtins.input = old
    return [out.text(), error]
