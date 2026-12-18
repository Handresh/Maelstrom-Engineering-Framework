// The upstream engine falls back to its built-in change-detection hash.
import { SiglumCompiler, resolveRuntime } from "https://esm.sh/@siglum/engine@0.2.2?bundle&external=blake3-wasm";

let ready;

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

export async function compile(source) {
  if (!ready) {
    ready = initialize().catch((failure) => {
      ready = undefined;
      throw failure;
    });
  }
  try {
    const compiler = await ready;
    const result = await compiler.compile(source, { engine: "pdflatex" });
    if (!result.success || !result.pdf) throw new Error(result.error || result.log);
    return new Blob([result.pdf], { type: "application/pdf" });
  } catch (failure) {
    console.error(failure);
    throw new Error("No se pudo compilar el PDF con LaTeX. Puedes descargar el .tex e intentarlo de nuevo.");
  }
}
