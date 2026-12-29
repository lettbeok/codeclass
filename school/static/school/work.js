(() => {
  const editor = createEditor($("#editor"), page.code, { label: "Код ученика" });
  let runner;
  const get = () => runner ||= new PyRunner(page.pyodide);
  const status = $("#status");
  async function busy(button, work) {
    button.disabled = true; status.textContent = "Выполняется…";
    try { await work(); status.textContent = ""; } catch (e) { status.textContent = e.message; }
    button.disabled = false;
  }
  $("#run").onclick = e => busy(e.target, async () =>
    showOutput($("#output"), await get().run(editor.state.doc.toString(), $("#stdin").value, true)));
  $("#recheck").onclick = e => busy(e.target, async () => {
    // Перепроверяется именно сданный код, а не то, что учитель изменил в редакторе.
    const outputs = await get().runTests(page.code, page.tests);
    const r = await post(`/teacher/work/${page.workId}/recheck/`, { outputs });
    showResults($("#results"), r.results);
    $("#auto").textContent = r.total ? `${r.score} из 10, тестов пройдено ${r.passed} из ${r.total}` : "нет тестов";
    $("#recheck-note").textContent = r.changed ? "Результат отличается от того, что был при сдаче. Балл автопроверки обновлён." : "Результат совпал с тем, что был при сдаче.";
  });
})();
