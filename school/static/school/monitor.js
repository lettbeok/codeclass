/* Учёт действий ученика: копирование, вставка, уход на другую вкладку или в другое окно. */
(() => {
  const where = JSON.parse($("#monitor-config").textContent);   // {student, topic, task, trackClose}
  const MIN_AWAY = 1000;                                        // уходы короче секунды не записываем
  const KEY = "copied-" + where.student;
  const uuid = () => ("10000000-1000-4000-8000-100000000000").replace(/[018]/g,
    c => (+c ^ crypto.getRandomValues(new Uint8Array(1))[0] & 15 >> +c / 4).toString(16));

  // Если связи нет, событие остаётся в очереди и отправляется позже с правильным временем.
  let queue = [], sending = false;
  function send(event) { queue.push({ at: Date.now(), ...event }); flush(); }
  const body = ({ at, ...e }) => ({ topic: where.topic, task: where.task, ...e, ago: (Date.now() - at) / 1000 });
  async function flush() {
    if (sending) return;
    sending = true;
    while (queue.length) {
      const event = queue[0];
      try { await post("/api/event/", body(event), { keepalive: true }); }
      catch (e) { if (!e.status || e.status >= 500) break; }
      queue = queue.filter(x => x !== event);
    }
    sending = false;
  }
  setInterval(flush, 5000);

  const norm = s => s.replace(/\r/g, "").trim();
  const remembered = () => { try { return JSON.parse(sessionStorage.getItem(KEY)) || []; } catch { return []; } };
  const remember = s => { try { sessionStorage.setItem(KEY, JSON.stringify([norm(s).slice(0, 20000), ...remembered()].slice(0, 20))); } catch { } };

  for (const kind of ["copy", "cut"]) addEventListener(kind, e => {
    const text = e.clipboardData?.getData("text/plain") || fieldSelection(e.target) || String(getSelection());
    if (!text) return;
    remember(text);
    send({ uuid: uuid(), kind, text: text.slice(0, 2000), length: text.length });
  });
  function fieldSelection(t) {
    return t && typeof t.selectionStart === "number" ? t.value.slice(t.selectionStart, t.selectionEnd) : "";
  }
  function pasted(data) {
    const text = data?.getData("text/plain") || "";
    if (!text) return;
    send({ uuid: uuid(), kind: "paste", text: text.slice(0, 2000), length: text.length,
           fromSite: remembered().includes(norm(text).slice(0, 20000)) });
  }
  addEventListener("paste", e => pasted(e.clipboardData), true);
  let ownDrag = false;
  addEventListener("dragstart", () => { ownDrag = true; }, true);
  addEventListener("dragend", () => { ownDrag = false; }, true);
  addEventListener("drop", e => { if (!ownDrag) pasted(e.dataTransfer); }, true);

  let away = null, closing = false;
  function leave() {
    if (closing) return;
    if (!away) {
      away = { uuid: uuid(), at: Date.now(), kind: "window" };
      away.timer = setTimeout(startAway, MIN_AWAY);
    }
    if (document.hidden) away.kind = "tab";
  }
  function startAway() { if (away) { away.sent = true; send({ uuid: away.uuid, kind: away.kind, at: away.at }); } }
  function back() {
    if (!away) return;
    clearTimeout(away.timer);
    const ms = Date.now() - away.at;
    if (away.sent || ms >= MIN_AWAY) send({ uuid: away.uuid, kind: away.kind, at: away.at, duration: ms / 1000 });
    away = null;
  }
  document.addEventListener("visibilitychange", () => document.hidden ? leave() : document.hasFocus() && back());
  addEventListener("blur", leave);
  addEventListener("focus", () => { if (!document.hidden) back(); });

  addEventListener("pagehide", () => {
    back(); closing = true;
    if (where.trackClose && !window.workSubmitted) queue.push({ uuid: uuid(), kind: "close", at: Date.now() });
    // Страница закрывается: отправляем всё сразу, не дожидаясь ответов.
    for (const e of queue) fetch("/api/event/", { method: "POST", keepalive: true, body: JSON.stringify(body(e)),
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf } }).catch(() => { });
  });
  addEventListener("pageshow", e => { if (e.persisted) location.reload(); });
  if (where.task) setTimeout(() => send({ kind: "opened" }), 500);
})();
