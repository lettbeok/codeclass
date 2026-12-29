/* Запуск Python в браузере.
   Программа работает в изолированном iframe внутри отдельного потока: у неё нет доступа
   к странице и к учётной записи, а бесконечный цикл можно остановить по времени. */
(() => {
  const PY = String.raw`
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
    sys.stdin = io.StringIO(stdin)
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
`;

  const WORKER = `
    let run;
    const ready = (async () => {
      const { loadPyodide } = await import(BASE + "pyodide.mjs");
      const py = await loadPyodide({ indexURL: BASE });
      py.runPython(PY);
      run = py.globals.get("run_user");
      postMessage({ ready: true });
    })().catch(e => postMessage({ failed: String(e) }));
    onmessage = async ({ data }) => {
      await ready;
      let out = "", error = "";
      try { const r = run(data.code, data.stdin, data.echo); [out, error] = r.toJs(); r.destroy(); }
      catch (e) { error = "Программа остановлена.\\n\\n" + String(e).slice(-600); }
      postMessage({ id: data.id, out, error });
    };`;

  // Этот код выполняется внутри iframe.
  function host(source, limit) {
    let worker, ready, current = null, timer;
    const queue = [];
    const tell = m => parent.postMessage({ pyrunner: true, ...m }, "*");
    function boot() {
      ready = false;
      worker = new Worker("data:text/javascript;charset=utf-8," + encodeURIComponent(source), { type: "module" });
      worker.onmessage = ({ data }) => {
        if (data.ready) { ready = true; tell({ ready: true }); next(); }
        else if (data.failed) tell({ failed: data.failed });
        else if (current && data.id === current.id) finish(data);
      };
      worker.onerror = e => tell({ failed: e.message || "worker" });
    }
    function finish(result) { clearTimeout(timer); current = null; tell(result); next(); }
    function next() {
      if (!ready || current || !queue.length) return;
      current = queue.shift();
      worker.postMessage(current);
      timer = setTimeout(() => {
        const id = current.id;
        worker.terminate(); boot();
        finish({ id, out: "", error: `Программа работала дольше ${limit} секунд и была остановлена. Возможно, цикл не заканчивается.` });
      }, limit * 1000);
    }
    onmessage = e => { if (e.source === parent) { queue.push(e.data); next(); } };
    boot();
  }

  class PyRunner {
    constructor(base, limit = 10) {
      this.pending = new Map(); this.n = 0; this.state = "loading"; this.onstate = null;
      const source = `const BASE=${JSON.stringify(new URL(base, location.href).href)};const PY=${JSON.stringify(PY)};${WORKER}`;
      const frame = this.frame = document.createElement("iframe");
      frame.setAttribute("sandbox", "allow-scripts");
      frame.hidden = true; frame.title = "Python";
      frame.srcdoc = `<script>(${host})(${JSON.stringify(source).replace(/</g, "\\u003c")}, ${limit})<\/script>`;
      addEventListener("message", ({ source, data }) => {
        if (source !== frame.contentWindow || !data || !data.pyrunner) return;
        if (data.ready) this.set("ready");
        else if (data.failed) {
          this.set("failed");
          for (const done of this.pending.values()) done({ out: "", error: "Python не загрузился. Обновите страницу или попробуйте свежую версию Chrome или Edge." });
          this.pending.clear();
        } else if (this.pending.has(data.id)) {
          const done = this.pending.get(data.id); this.pending.delete(data.id);
          done({ out: String(data.out), error: String(data.error) });
        }
      });
      this.loaded = new Promise(r => frame.addEventListener("load", r, { once: true }));
      document.body.append(frame);
    }
    set(state) { this.state = state; if (this.onstate) this.onstate(state); }
    async run(code, stdin = "", echo = false) {
      await this.loaded;
      if (this.state === "failed") return { out: "", error: "Python не загрузился. Обновите страницу." };
      return new Promise(done => {
        const id = ++this.n; this.pending.set(id, done);
        this.frame.contentWindow.postMessage({ id, code, stdin, echo }, "*");
      });
    }
    async runTests(code, tests) {
      const outputs = {};
      for (const t of tests) outputs[t.id] = await this.run(code, t.stdin, false);
      return outputs;
    }
  }
  window.PyRunner = PyRunner;
})();
