(() => {
  const total = $("#id_tests-TOTAL_FORMS"), list = $("#tests"), template = $("#empty-test");
  $("#add-test").onclick = () => {
    const holder = el("div");
    holder.innerHTML = template.innerHTML.replaceAll("__prefix__", total.value);
    const row = holder.firstElementChild;
    list.append(row); total.value = +total.value + 1; row.querySelector("textarea").focus();
  };
  list.addEventListener("change", e => {
    if (e.target.name.endsWith("-DELETE")) e.target.closest(".test-row").classList.toggle("removed", e.target.checked);
  });
})();
