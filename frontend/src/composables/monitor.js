/* Учёт действий ученика: копирование, вставка, уход на другую вкладку или в другое окно. */
import { student as api } from "@/api/student";
import { onBeforeLogout } from "@/stores/session";

const MIN_AWAY = 1000;          // уходы короче секунды не записываем
const uuid = () => ("10000000-1000-4000-8000-100000000000").replace(/[018]/g,
  c => (+c ^ crypto.getRandomValues(new Uint8Array(1))[0] & 15 >> +c / 4).toString(16));
const norm = s => s.replace(/\r/g, "").trim();

/* Очередь общая для всех страниц. Если связи нет, событие остаётся в ней
   и отправляется позже с правильным временем. */
let queue = [], sending = null;
const body = ({ at, ...e }) => ({ ...e, ago: (Date.now() - at) / 1000 });

function flush() {
  return sending ||= (async () => {
    while (queue.length) {
      const event = queue[0];
      try { await api.event(body(event)); }
      catch (e) { if (!e.status || e.status >= 500) break; }
      queue = queue.filter(x => x !== event);
    }
  })().finally(() => { sending = null; });
}
setInterval(flush, 5000);

/** where: {student, topic, task, trackClose}. Возвращает {stop}. */
export function startMonitor(where) {
  const KEY = "copied-" + where.student;
  const abort = new AbortController();
  const on = (target, name, handler, capture = false) =>
    target.addEventListener(name, handler, { capture, signal: abort.signal });
  const send = event => {
    queue.push({ at: Date.now(), topic: where.topic, task: where.task ?? null, ...event });
    flush();
  };

  // ---------- копирование и вставка ----------
  const remembered = () => { try { return JSON.parse(sessionStorage.getItem(KEY)) || []; } catch { return []; } };
  const remember = s => {
    try { sessionStorage.setItem(KEY, JSON.stringify([norm(s).slice(0, 20000), ...remembered()].slice(0, 20))); } catch { }
  };
  const fieldSelection = t =>
    t && typeof t.selectionStart === "number" ? t.value.slice(t.selectionStart, t.selectionEnd) : "";
  for (const kind of ["copy", "cut"]) on(window, kind, e => {
    const text = e.clipboardData?.getData("text/plain") || fieldSelection(e.target) || String(getSelection());
    if (!text) return;
    remember(text);
    send({ uuid: uuid(), kind, text: text.slice(0, 2000), length: text.length });
  });
  function pasted(data) {
    const text = data?.getData("text/plain") || "";
    if (!text) return;
    send({ uuid: uuid(), kind: "paste", text: text.slice(0, 2000), length: text.length,
           fromSite: remembered().includes(norm(text).slice(0, 20000)) });
  }
  let ownDrag = false;
  on(window, "paste", e => pasted(e.clipboardData), true);
  on(window, "dragstart", () => { ownDrag = true; }, true);
  on(window, "dragend", () => { ownDrag = false; }, true);
  on(window, "drop", e => { if (!ownDrag) pasted(e.dataTransfer); }, true);

  // ---------- уход со страницы ----------
  let away = null, stopped = false;
  function leave() {
    if (!away) {
      away = { uuid: uuid(), at: Date.now(), kind: "window" };
      away.timer = setTimeout(startAway, MIN_AWAY);
    }
    if (document.hidden) away.kind = "tab";
  }
  function startAway() {
    if (away) { away.sent = true; send({ uuid: away.uuid, kind: away.kind, at: away.at }); }
  }
  function back() {
    if (!away) return;
    clearTimeout(away.timer);
    const ms = Date.now() - away.at;
    if (away.sent || ms >= MIN_AWAY) send({ uuid: away.uuid, kind: away.kind, at: away.at, duration: ms / 1000 });
    away = null;
  }
  on(document, "visibilitychange", () => document.hidden ? leave() : document.hasFocus() && back());
  on(window, "blur", leave);
  on(window, "focus", () => { if (!document.hidden) back(); });

  const opened = where.task ? setTimeout(() => send({ kind: "opened" }), 500) : 0;

  /** submitted: работа сдана, уход со страницы больше не нужно записывать. */
  function stop({ submitted = false } = {}) {
    if (stopped) return flush();
    stopped = true;
    clearTimeout(opened);
    back();
    abort.abort();
    forgetLogout();
    if (where.trackClose && !submitted) send({ uuid: uuid(), kind: "close" });
    return flush();
  }
  const forgetLogout = onBeforeLogout(async () => {
    await stop();
    queue = [];                 // чужие события не должны уйти от имени следующего ученика
  });

  on(window, "pagehide", () => {
    stop();
    // Страница закрывается: отправляем всё сразу, не дожидаясь ответов.
    for (const e of queue) api.event(body(e)).catch(() => { });
  });
  return { stop };
}

// Страница восстановлена кнопкой «Назад» после закрытия: учёт на ней уже остановлен.
addEventListener("pageshow", e => { if (e.persisted) location.reload(); });
