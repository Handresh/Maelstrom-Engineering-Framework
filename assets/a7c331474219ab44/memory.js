import { getVisualField, replaceGeneratedSections, setVisualField } from "./memory-document.js";
import { createPdfPreview } from "./pdf-preview.js";

export function saveReport(blob, format) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `memoria-gas-revision.${format}`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export function createMemoryEditor(loadSource) {
  const scenarioStatus = document.querySelector("#memory-scenario");
  const editorError = document.querySelector("#memory-editor-error");
  const compileError = document.querySelector("#memory-compile-error");
  const sourceInput = document.querySelector("#memory-source");
  const visual = document.querySelector("#memory-visual");
  const visualNote = document.querySelector("#memory-visual-note");
  const code = document.querySelector("#memory-code");
  const modeVisual = document.querySelector("#mode-visual");
  const modeLatex = document.querySelector("#mode-latex");
  const fields = [...visual.querySelectorAll("[data-field]")];
  const update = document.querySelector("#memory-refresh");
  const downloadTex = document.querySelector("#memory-download-tex");
  const downloadPdf = document.querySelector("#memory-download-pdf");
  const openPdf = document.querySelector("#memory-preview-link");
  const previewStatus = document.querySelector("#memory-preview-status");
  const showPdf = createPdfPreview();
  let visible = false;
  let scenario = null;
  let draft = null;
  let draftScenario = null;
  let requested = null;
  let pendingResult = null;
  let sourceError = "";
  let timer = 0;
  let compiling = false;
  let failed = null;
  let preview = null;

  function currentDraft() {
    return scenario !== null && draftScenario === scenario && draft?.trim();
  }

  function showError(element, message) {
    element.textContent = message;
    element.hidden = !message;
  }

  function updateStatus() {
    const ready = Boolean(currentDraft());
    const currentPdf = ready && preview?.source === draft;
    const failure = ready && failed?.source === draft ? failed.message : "";
    update.disabled = compiling || (!ready && (
      !scenario || requested === scenario || pendingResult !== null || draftScenario === scenario
    ));
    downloadTex.disabled = !ready;
    downloadPdf.disabled = !currentPdf;
    openPdf.hidden = !preview;
    openPdf.textContent = currentPdf ? "Abrir PDF" : "Abrir PDF anterior";
    if (!scenario) {
      scenarioStatus.textContent = "Calcula el escenario para actualizar la memoria.";
    } else if (pendingResult) {
      scenarioStatus.textContent = "Hay resultados nuevos pendientes de aplicar a la memoria.";
    } else if (draftScenario !== scenario) {
      scenarioStatus.textContent = sourceError ? "La memoria está pendiente de actualizar." : "Preparando la memoria del escenario…";
    } else {
      scenarioStatus.textContent = "Los datos y resultados corresponden al último cálculo.";
    }

    if (currentPdf) {
      previewStatus.textContent = "Vista previa actualizada.";
    } else if (compiling) {
      previewStatus.textContent = preview ? "Compilando LaTeX. Se muestra el PDF anterior." : "Compilando LaTeX…";
    } else if (failure) {
      previewStatus.textContent = preview ? "Se muestra el último PDF válido." : "La vista previa está pendiente.";
    } else if (ready) {
      previewStatus.textContent = preview ? "Preparando la vista previa. Se muestra el PDF anterior." : "Preparando la vista previa…";
    } else if (draftScenario === scenario && draft !== null) {
      previewStatus.textContent = "Escribe código LaTeX para generar la vista previa.";
    } else {
      previewStatus.textContent = preview ? "Se muestra el último PDF válido." : "La vista previa aparecerá cuando haya un cálculo.";
    }

    const mergeError = pendingResult
      ? "Recupera los marcadores MAELSTROM del código para aplicar los resultados nuevos."
      : "";
    showError(editorError, sourceError || mergeError);
    showError(compileError, failure);
  }

  function renderFields() {
    let custom = false;
    for (const field of fields) {
      const value = draft === null ? null : getVisualField(draft, field.dataset.field);
      if (value === null) {
        field.disabled = true;
        if (field.type !== "color" && field.tagName !== "SELECT") field.value = "";
        if (draft !== null) custom = true;
      } else {
        field.disabled = false;
        if (field.value !== value) field.value = value;
      }
    }
    visualNote.hidden = !custom;
    sourceInput.disabled = draft === null;
    if (sourceInput.value !== (draft ?? "")) sourceInput.value = draft ?? "";
  }

  function schedulePreview(delay = 850) {
    clearTimeout(timer);
    timer = 0;
    if (visible && currentDraft() && preview?.source !== draft) {
      timer = setTimeout(() => {
        timer = 0;
        compilePreview();
      }, delay);
    }
    updateStatus();
  }

  async function compilePreview(force = false) {
    if (!visible || !currentDraft() || compiling || (!force && preview?.source === draft)) return;
    const source = draft;
    compiling = true;
    failed = null;
    updateStatus();
    try {
      const { compile } = await import("./latex.js");
      const blob = await compile(source);
      if (!currentDraft() || draft !== source) return;
      const previous = preview?.url;
      const url = URL.createObjectURL(blob);
      preview = { source, blob, url };
      openPdf.href = url;
      if (previous) URL.revokeObjectURL(previous);
      showPdf(blob);
    } catch (failure) {
      if (currentDraft() && draft === source) {
        failed = { source, message: failure.message || "Revisa el código LaTeX." };
      }
    } finally {
      compiling = false;
      if (draft !== source && !timer) schedulePreview(0);
      updateStatus();
    }
  }

  function applyScenario() {
    if (!pendingResult) return;
    const { result, source } = pendingResult;
    const merged = draft === null ? source : replaceGeneratedSections(draft, source);
    if (merged === null) return;
    draft = merged;
    draftScenario = result;
    pendingResult = null;
  }

  async function syncScenario() {
    if (!visible || !scenario || draftScenario === scenario || requested === scenario || pendingResult) return;
    const result = scenario;
    requested = result;
    sourceError = "";
    updateStatus();
    try {
      const source = await loadSource(result.inputs);
      if (scenario !== result) return;
      pendingResult = { result, source };
      applyScenario();
      renderFields();
      schedulePreview(0);
    } catch (failure) {
      if (scenario === result) sourceError = failure.message || "No se pudo preparar la memoria. Vuelve a intentar.";
    } finally {
      if (requested === result) requested = null;
      updateStatus();
    }
  }

  function editSource(value) {
    draft = value;
    failed = null;
    applyScenario();
    renderFields();
    schedulePreview();
  }

  function selectMode(mode) {
    const visualSelected = mode === "visual";
    visual.hidden = !visualSelected;
    code.hidden = visualSelected;
    modeVisual.setAttribute("aria-pressed", String(visualSelected));
    modeLatex.setAttribute("aria-pressed", String(!visualSelected));
  }

  for (const field of fields) {
    field.addEventListener("input", () => editSource(setVisualField(draft, field.dataset.field, field.value)));
  }
  sourceInput.addEventListener("input", () => editSource(sourceInput.value));
  modeVisual.addEventListener("click", () => selectMode("visual"));
  modeLatex.addEventListener("click", () => selectMode("latex"));
  update.addEventListener("click", () => {
    clearTimeout(timer);
    timer = 0;
    if (currentDraft()) compilePreview(true);
    else syncScenario();
  });
  downloadTex.addEventListener("click", () => {
    if (currentDraft()) saveReport(new Blob([draft], { type: "application/x-tex;charset=utf-8" }), "tex");
  });
  downloadPdf.addEventListener("click", () => {
    if (currentDraft() && preview?.source === draft) saveReport(preview.blob, "pdf");
  });

  return {
    setScenario(result) {
      scenario = result;
      pendingResult = null;
      sourceError = "";
      if (visible && result) syncScenario();
      schedulePreview();
    },
    setVisible(value) {
      visible = value;
      if (visible) syncScenario();
      if (visible && failed?.source === draft) updateStatus();
      else schedulePreview(0);
    },
  };
}
