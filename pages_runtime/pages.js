const workerUrl = new URL("./pages-worker.js", import.meta.url);
const timeoutMs = 90_000;
const pending = new Map();
let worker;
let sequence = 0;

function reset(message) {
  worker?.terminate();
  worker = undefined;
  for (const { reject, timer } of pending.values()) {
    clearTimeout(timer);
    reject(new Error(message));
  }
  pending.clear();
}

function getWorker() {
  if (worker) return worker;
  worker = new Worker(workerUrl);
  worker.addEventListener("message", ({ data }) => {
    const request = pending.get(data.id);
    if (!request) return;
    pending.delete(data.id);
    clearTimeout(request.timer);
    if (data.error) request.reject(new Error(data.error));
    else request.resolve(data.result);
  });
  worker.addEventListener("error", () => {
    reset("No se pudo iniciar Python en el navegador. Vuelve a intentar.");
  });
  return worker;
}

function send(action, inputs) {
  const id = ++sequence;
  const active = getWorker();
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      reset("La herramienta tardó demasiado en cargar. Comprueba la conexión y vuelve a intentar.");
    }, timeoutMs);
    pending.set(id, { resolve, reject, timer });
    active.postMessage({ id, action, inputs });
  });
}

export function demo() {
  return send("demo");
}

export function calculate(inputs) {
  return send("calculate", inputs);
}

export async function tex(inputs) {
  return new Blob([await source(inputs)], { type: "application/x-tex;charset=utf-8" });
}

export function source(inputs) {
  return send("tex", inputs);
}

export async function report(inputs) {
  const { compile } = await import("./latex.js");
  return compile(await source(inputs));
}
