/* Примеры кода в теории превращаются в маленькие редакторы с кнопкой «Запустить». */
(() => {
  const blocks = document.querySelectorAll(".theory pre > code.language-python");
  if (!blocks.length) return;
  let runner;
  for (const code of blocks) {
    const box = el("div", "snippet"), area = el("div", "editor"), bar = el("div", "bar");
    const button = el("button", "btn small", "Запустить"), out = el("div", "output");
    button.type = "button"; out.hidden = true;
    const source = code.textContent.replace(/\n$/, "");
    let stdin = null;
    bar.append(button);
    if (/\binput\s*\(/.test(source)) {
      const label = el("label", "stdin", "Ввод, каждое значение на своей строке");
      stdin = el("textarea", "mono"); stdin.rows = 2; label.append(stdin); bar.prepend(label);
    }
    box.append(area, bar, out);
    code.parentElement.replaceWith(box);
    const editor = createEditor(area, source, { label: "Пример кода" });
    button.onclick = async () => {
      runner ||= new PyRunner(page.pyodide);
      button.disabled = true; button.textContent = "Выполняется…";
      showOutput(out, await runner.run(editor.state.doc.toString(), stdin ? stdin.value : "", true));
      button.disabled = false; button.textContent = "Запустить";
    };
  }
})();
