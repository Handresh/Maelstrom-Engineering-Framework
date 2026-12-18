// The upstream engine falls back to its built-in change-detection hash.
import { SiglumCompiler, resolveRuntime } from "https://esm.sh/@siglum/engine@0.2.2?bundle&external=blake3-wasm";

let ready;
let queued = Promise.resolve();

async function initialize() {
  const runtime = await resolveRuntime();
  const compiler = new SiglumCompiler({
    ...runtime,
    workerUrl: new URL("./latex-worker.js", import.meta.url).href,
    enableDocCache: false,
  });
  await compiler.init();
  return compiler;
}

async function compileSource(source) {
  if (!ready) {
    ready = initialize().catch((failure) => {
      ready = undefined;
      throw failure;
    });
  }
  const compiler = await ready.catch(() => {
    throw new Error("No se pudo iniciar LaTeX. Puedes volver a intentar o descargar el .tex.");
  });
  const result = await compiler.compile(source, { engine: "pdflatex" });
  if (!result.success || !result.pdf) {
    throw new Error(result.error || "Revisa el código LaTeX e intenta compilar otra vez.");
  }
  return new Blob([result.pdf], { type: "application/pdf" });
}

export function compile(source) {
  const operation = queued.then(() => compileSource(source));
  queued = operation.catch(() => {});
  return operation;
}
