(() => {
  const runner = new PyRunner(page.pyodide), url = `/api/task/${page.taskId}/`;
  const run = $("#run"), check = $("#check"), submit = $("#submit"), reset = $("#reset");
  const out = $("#output"), results = $("#results"), status = $("#status"), saved = $("#saved");
  const buttons = [run, check, submit].filter(Boolean);
  const say = (text, bad = false) => { status.textContent = text; status.classList.toggle("bad", bad); };
  say("Python загружается…");
  runner.onstate = s => say(s === "failed" ? "Python не загрузился. Нужен свежий Chrome или Edge." : "", s === "failed");

  let dirty = false, timer, locked = page.locked;
  const editor = createEditor($("#editor"), page.code, { readOnly: page.locked, onChange: () => {
    if (page.preview || locked) return;
    dirty = true; saved.textContent = "Сохранение…";
    clearTimeout(timer); timer = setTimeout(save, 1500);
  } });
  const code = () => editor.state.doc.toString();
  async function save() {
    if (!dirty) return;
    dirty = false;
    try { await post(url + "draft/", { code: code() }); if (!dirty) saved.textContent = "Черновик сохранён"; }
    catch (e) {
      dirty = true; saved.textContent = e.status === 401 ? e.message : "Не сохранено, повторяем…";
      if (e.status !== 401) timer = setTimeout(save, 4000);
    }
  }
  addEventListener("pagehide", () => { if (dirty && !locked) post(url + "draft/", { code: code() }, { keepalive: true }).catch(() => { }); });

  async function busy(text, work) {
    buttons.forEach(b => b.disabled = true); say(text);
    try { await work(); say(""); } catch (e) { say(e.message, true); }
    buttons.forEach(b => b.disabled = false);
  }
  run.onclick = () => busy("Программа выполняется…", async () => {
    showOutput(out, await runner.run(code(), $("#stdin").value, true));
  });
  if (check) check.onclick = () => busy("Проверяем…", async () => {
    // Упражнение сохраняется при каждой проверке. Работа на оценивание проверяется только на примерах.
    const send = !page.graded && !page.preview;
    const tests = page.graded && !page.preview ? page.tests.filter(t => !t.hidden) : page.tests;
    const source = code(), outputs = await runner.runTests(source, tests);
    const r = await post(url + (send ? "submit/" : "check/"), { code: source, outputs });
    showResults(results, r.results);
  });
  if (submit) {
    const dialog = $("#confirm");
    submit.onclick = () => dialog.showModal();
    $("#confirm-yes").onclick = () => { dialog.close(); busy("Проверяем и сдаём работу…", async () => {
      const source = code(), outputs = await runner.runTests(source, page.tests);
      clearTimeout(timer); dirty = false;
      await post(url + "submit/", { code: source, outputs });
      locked = true; window.workSubmitted = true;
      location.reload();
    }); };
    $("#confirm-no").onclick = () => dialog.close();
  }
  if (reset) reset.onclick = () => {
    if (reset.dataset.sure) {
      editor.dispatch({ changes: { from: 0, to: editor.state.doc.length, insert: page.starter } });
      delete reset.dataset.sure; reset.textContent = "Начать заново";
    } else {
      reset.dataset.sure = 1; reset.textContent = "Точно стереть код?";
      setTimeout(() => { delete reset.dataset.sure; reset.textContent = "Начать заново"; }, 4000);
    }
  };
})();
