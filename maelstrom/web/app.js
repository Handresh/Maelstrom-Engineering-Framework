"use strict";

const form = document.querySelector("#scenario-form");
const loadDemo = document.querySelector("#load-demo");
const submit = document.querySelector("#calculate");
const download = document.querySelector("#download");
const status = document.querySelector("#status");
const error = document.querySelector("#error");
const content = document.querySelector("#result-content");
const exampleNote = document.querySelector("#example-note");
const properties = document.querySelector("#gas-properties");
let revision = 0;
let lastResult = null;
let downloading = false;

function format(value, fractionDigits) {
  return value.toLocaleString("es-CL", {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  });
}

function showError(message = "") {
  error.textContent = message;
  error.hidden = !message;
}

function invalidate(message) {
  revision += 1;
  lastResult = null;
  content.hidden = true;
  download.disabled = true;
  status.textContent = message;
  showError();
}

async function post(path, data) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    const failure = await response.json().catch(() => ({}));
    throw new Error(failure.error || "El servidor local no pudo completar la solicitud.");
  }
  return response;
}

function render(result) {
  const { principal, branch, inputs, intermediate_bar_abs: connection } = result;
  document.querySelector("#point-inlet").textContent = format(principal.inlet_bar_abs, 4);
  document.querySelector("#point-junction").textContent = format(connection, 4);
  document.querySelector("#point-outlet").textContent = format(branch.outlet_bar_abs, 4);

  const summary = document.querySelector("#velocity-summary");
  const cards = [["Matriz", principal], ["Ramal", branch]].map(([label, segment]) => {
    const card = document.createElement("div");
    card.className = "velocity-card";
    const title = document.createElement("span");
    title.className = "velocity-title";
    title.textContent = `Velocidad · ${label}`;
    const value = document.createElement("strong");
    value.textContent = format(segment.velocity_ms, 2);
    const unit = document.createElement("small");
    unit.textContent = " m/s";
    value.append(unit);
    const comparison = document.createElement("span");
    comparison.className = segment.below_threshold ? "comparison below" : "comparison review";
    comparison.textContent = segment.below_threshold ? "Bajo el umbral" : "Revisar velocidad";
    card.append(title, value, comparison);
    return card;
  });
  summary.replaceChildren(...cards);

  const rows = [
    ["Caudal de referencia (m³/h)", "flow_m3_h", 1],
    ["Pérdida de presión (kPa)", "loss_kpa", 3],
  ].map(([label, key, digits]) => {
    const row = document.createElement("tr");
    const heading = document.createElement("th");
    heading.scope = "row";
    heading.textContent = label;
    row.append(heading);
    for (const segment of [principal, branch]) {
      row.insertCell().textContent = format(segment[key], digits);
    }
    return row;
  });
  document.querySelector("#metrics-body").replaceChildren(...rows);
  status.textContent = `Umbral de comparación: ${inputs.velocity_limit_ms.toLocaleString("es-CL")} m/s.`;
  content.hidden = false;
}

async function calculate() {
  invalidate("Calculando el escenario…");
  const current = revision;
  const data = Object.fromEntries([...new FormData(form)].map(([key, value]) => [key, Number(value)]));
  try {
    const response = await post("/api/calculate", data);
    const result = await response.json();
    if (current !== revision) return;
    lastResult = result;
    render(result);
    download.disabled = downloading;
  } catch (failure) {
    if (current !== revision) return;
    status.textContent = "Cálculo pendiente";
    showError(failure.message);
  }
}

async function fillDemo() {
  invalidate("Cargando el ejemplo…");
  const current = revision;
  try {
    const response = await fetch("/api/demo");
    if (!response.ok) throw new Error("El ejemplo no está disponible.");
    const data = await response.json();
    if (current !== revision) return;
    for (const [name, value] of Object.entries(data)) {
      form.elements.namedItem(name).value = value;
    }
    exampleNote.hidden = false;
    await calculate();
  } catch (failure) {
    if (current !== revision) return;
    status.textContent = "Ingresa los datos del escenario para calcular.";
    showError(failure.message);
  }
}

form.addEventListener("input", () => {
  invalidate("Datos modificados. Calcula el escenario para actualizar los resultados.");
  exampleNote.hidden = true;
});
properties.addEventListener("invalid", () => { properties.open = true; }, true);
form.addEventListener("submit", (event) => {
  event.preventDefault();
  calculate();
});
loadDemo.addEventListener("click", fillDemo);

download.addEventListener("click", async () => {
  if (!lastResult || downloading) return;
  const snapshot = lastResult;
  downloading = true;
  download.disabled = true;
  download.textContent = "Generando PDF…";
  showError();
  try {
    const response = await post("/api/report", snapshot.inputs);
    const blob = await response.blob();
    if (lastResult !== snapshot) return;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "memoria-gas-revision.pdf";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
  } catch (failure) {
    if (lastResult === snapshot) showError(failure.message);
  } finally {
    downloading = false;
    download.textContent = "↓ Descargar PDF";
    download.disabled = !lastResult;
  }
});

loadDemo.disabled = false;
submit.disabled = false;
fillDemo();
