// Отдельный поток внутри iframe. Константы BASE и PY добавляет PyRunner.js.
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
  catch (e) { error = "Программа остановлена.\n\n" + String(e).slice(-600); }
  postMessage({ id: data.id, out, error });
};
