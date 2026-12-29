/* Запуск Python в браузере.
   Программа работает в изолированном iframe внутри отдельного потока: у неё нет доступа
   к странице и к учётной записи, а бесконечный цикл можно остановить по времени. */
import host from "./host.js?raw";
import python from "./run_user.py?raw";
import worker from "./worker.js?raw";

const PYODIDE = "/static/vendor/pyodide/";
const NOT_LOADED = "Python не загрузился. Обновите страницу или попробуйте свежую версию Chrome или Edge.";

export class PyRunner {
  constructor({ limit = 10, onstate = null } = {}) {
    this.pending = new Map();
    this.n = 0;
    this.state = "loading";
    this.onstate = onstate;
    const base = new URL(PYODIDE, location.href).href;
    const source = `const BASE=${JSON.stringify(base)};const PY=${JSON.stringify(python)};${worker}`;
    const frame = this.frame = document.createElement("iframe");
    frame.setAttribute("sandbox", "allow-scripts");
    frame.hidden = true;
    frame.title = "Python";
    frame.srcdoc = `<script>(${host}\n)(${JSON.stringify(source).replace(/</g, "\\u003c")}, ${limit})<\/script>`;
    this.onmessage = this.onmessage.bind(this);
    addEventListener("message", this.onmessage);
    this.loaded = new Promise(resolve => frame.addEventListener("load", resolve, { once: true }));
    document.body.append(frame);
  }

  onmessage({ source, data }) {
    if (source !== this.frame.contentWindow || !data || !data.pyrunner) return;
    if (data.ready) this.set("ready");
    else if (data.failed) { this.set("failed"); this.finishAll(NOT_LOADED); }
    else if (this.pending.has(data.id)) {
      const done = this.pending.get(data.id);
      this.pending.delete(data.id);
      done({ out: String(data.out), error: String(data.error) });
    }
  }

  set(state) {
    this.state = state;
    this.onstate?.(state);
  }

  finishAll(error) {
    for (const done of this.pending.values()) done({ out: "", error });
    this.pending.clear();
  }

  async run(code, stdin = "", echo = false) {
    await this.loaded;
    if (this.state === "failed") return { out: "", error: NOT_LOADED };
    return new Promise(done => {
      const id = ++this.n;
      this.pending.set(id, done);
      this.frame.contentWindow.postMessage({ id, code, stdin, echo }, "*");
    });
  }

  /** Результат в том виде, в каком его ждёт API: {id теста: {out, error}}. */
  async runTests(code, tests) {
    const outputs = {};
    for (const t of tests) outputs[t.id] = await this.run(code, t.stdin, false);
    return outputs;
  }

  /** Вызывать при уходе со страницы: вместе с iframe останавливается и поток с программой. */
  destroy() {
    removeEventListener("message", this.onmessage);
    this.onstate = null;
    this.frame.remove();
  }
}
