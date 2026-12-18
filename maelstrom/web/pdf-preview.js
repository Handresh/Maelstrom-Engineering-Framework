const pdfDist = "https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/build/";
let library;

function loadPdfLibrary() {
  if (!library) {
    library = import(pdfDist + "pdf.min.mjs").then((pdf) => {
      pdf.GlobalWorkerOptions.workerSrc = pdfDist + "pdf.worker.min.mjs";
      return pdf;
    }).catch((failure) => {
      library = undefined;
      throw failure;
    });
  }
  return library;
}

export function createPdfPreview() {
  const mount = document.querySelector("#memory-pdf-render");
  const placeholder = document.querySelector("#memory-placeholder");
  const fallback = document.querySelector("#memory-preview-fallback");
  const controls = document.querySelector("#memory-page-controls");
  const counter = document.querySelector("#memory-page-count");
  const previous = document.querySelector("#memory-page-prev");
  const next = document.querySelector("#memory-page-next");
  let loading;
  let pdf;
  let renderTask;
  let revision = 0;
  let page = 1;

  function showFallback() {
    mount.replaceChildren();
    placeholder.hidden = true;
    fallback.hidden = false;
    controls.hidden = true;
  }

  async function renderPage(number, current) {
    previous.disabled = next.disabled = true;
    try {
      const entry = await pdf.getPage(number);
      if (current !== revision) return;
      const base = entry.getViewport({ scale: 1 });
      const targetWidth = 800 * Math.min(window.devicePixelRatio || 1, 2);
      const viewport = entry.getViewport({ scale: targetWidth / base.width });
      const canvas = document.createElement("canvas");
      canvas.width = Math.ceil(viewport.width);
      canvas.height = Math.ceil(viewport.height);
      canvas.setAttribute("aria-label", `Página ${number} de ${pdf.numPages}`);
      renderTask = entry.render({ canvasContext: canvas.getContext("2d"), viewport });
      await renderTask.promise;
      if (current !== revision) return;
      mount.replaceChildren(canvas);
      placeholder.hidden = fallback.hidden = true;
      page = number;
      controls.hidden = pdf.numPages === 1;
      counter.textContent = `Página ${page} de ${pdf.numPages}`;
      previous.disabled = page === 1;
      next.disabled = page === pdf.numPages;
    } catch {
      if (current === revision) showFallback();
    }
  }

  previous.addEventListener("click", () => renderPage(page - 1, revision));
  next.addEventListener("click", () => renderPage(page + 1, revision));

  return async function showPdf(blob) {
    const current = ++revision;
    renderTask?.cancel();
    loading?.destroy().catch(() => {});
    loading = pdf = undefined;
    controls.hidden = true;
    fallback.hidden = true;
    try {
      const [pdfjs, data] = await Promise.all([loadPdfLibrary(), blob.arrayBuffer()]);
      if (current !== revision) return;
      loading = pdfjs.getDocument({ data, isEvalSupported: false });
      const opened = await loading.promise;
      if (current !== revision) return;
      pdf = opened;
      await renderPage(1, current);
    } catch {
      if (current === revision) showFallback();
    }
  };
}
