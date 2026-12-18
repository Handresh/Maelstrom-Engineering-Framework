"use strict";

const indexURL = "https://cdn.jsdelivr.net/pyodide/v0.28.3/full/";
const pythonFiles = ["__init__.py", "gas.py", "report.py", "browser.py", "memoria.tex"];
let runtime;

async function loadRuntime() {
  if (typeof loadPyodide !== "function") importScripts(indexURL + "pyodide.js");
  const py = await loadPyodide({ indexURL });
  py.FS.mkdirTree("/home/pyodide/maelstrom");
  await Promise.all(pythonFiles.map(async (file) => {
    const response = await fetch(new URL(`./maelstrom/${file}`, self.location.href));
    if (!response.ok) throw new Error(`No se pudo cargar ${file}.`);
    py.FS.writeFile(`/home/pyodide/maelstrom/${file}`, await response.text());
  }));
  return py;
}

self.addEventListener("message", async ({ data }) => {
  const { id, action, inputs } = data;
  try {
    if (!runtime) {
      runtime = loadRuntime().catch((failure) => {
        runtime = undefined;
        throw failure;
      });
    }
    const py = await runtime;
    const execute = py.pyimport("maelstrom.browser");
    try {
      const outcome = JSON.parse(execute.respond(action, JSON.stringify(inputs ?? null)));
      self.postMessage({ id, ...outcome });
    } finally {
      execute.destroy();
    }
  } catch (failure) {
    console.error(failure);
    const error = "No se pudo cargar el motor Python. Comprueba la conexión y vuelve a intentar.";
    self.postMessage({ id, error });
  }
});
