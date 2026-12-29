const $ = (s, root = document) => root.querySelector(s);
const page = JSON.parse($("#page-config")?.textContent || "{}");
const csrf = $("meta[name=csrf]").content;

async function post(url, body, options = {}) {
  const r = await fetch(url, { method: "POST", body: JSON.stringify(body),
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf }, ...options });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(data.error || "Нет связи с сайтом. Попробуйте ещё раз."), { status: r.status });
  return data;
}
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function showOutput(box, { out, error }) {
  box.hidden = false; box.replaceChildren();
  if (out) box.append(el("pre", "out", out));
  if (error) box.append(el("pre", "err", error));
  if (!out && !error) box.append(el("p", "muted", "Программа выполнена, но ничего не вывела."));
}
function showResults(box, results) {
  box.hidden = false; box.replaceChildren();
  if (!results.length) { box.append(el("p", "muted", "У этой задачи нет тестов.")); return; }
  box.append(el("p", "result-head", `Пройдено тестов: ${results.filter(r => r.ok).length} из ${results.length}`));
  for (const r of results) {
    const d = el("details", "test " + (r.ok ? "ok" : "bad"));
    d.append(el("summary", "", `Тест ${r.number}: ${r.ok ? "верно" : "неверно"}${r.hidden ? " (скрытый)" : ""}`));
    if (!r.shown) d.append(el("p", "muted", "Данные этого теста не показываются."));
    else {
      const pair = (name, text, cls = "") => { d.append(el("div", "label", name), el("pre", cls, text || "(пусто)")); };
      if (r.stdin) pair("Входные данные", r.stdin);
      pair("Должно получиться", r.expected);
      pair("Ваша программа вывела", r.out);
      if (r.error) pair("Ошибка", r.error, "err");
      if (!r.ok) d.open = true;
    }
    box.append(d);
  }
}
document.addEventListener("submit", e => {
  const text = e.submitter?.dataset.confirm || e.target.dataset.confirm;
  if (text && !confirm(text)) e.preventDefault();
});
