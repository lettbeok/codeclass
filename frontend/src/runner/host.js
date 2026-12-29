// Выполняется внутри изолированного iframe. Файл вставляется туда как текст, поэтому здесь одна функция без импортов.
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
