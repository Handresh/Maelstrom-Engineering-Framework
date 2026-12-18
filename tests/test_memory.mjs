import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { getVisualField, replaceGeneratedSections, setVisualField } from "../maelstrom/web/memory-document.js";

const template = readFileSync(new URL("../maelstrom/memoria.tex", import.meta.url), "utf8");

test("edits visual fields without altering other LaTeX", () => {
  const title = "Revisión #1, presión & caudal (100%)";
  const withTitle = setVisualField(template, "title", title);
  const note = "Primera línea\nCaudal de referencia";
  let updated = setVisualField(withTitle, "note", note);
  updated = setVisualField(updated, "color", "#b64921");
  updated = setVisualField(updated, "layout", "center");
  assert.equal(getVisualField(updated, "title"), title);
  assert.equal(getVisualField(updated, "note"), note);
  assert.equal(getVisualField(updated, "color"), "#b64921");
  assert.equal(getVisualField(updated, "layout"), "center");
  assert.ok(updated.includes("Revisión \\#1, presión \\& caudal (100\\%)"));
  assert.ok(updated.includes("\\sectionlabel{Resultados por tramo}"));
});

test("keeps custom LaTeX when a field cannot be represented in visual mode", () => {
  const custom = template.replace("Memoria de cálculo de cañerías de gas", "\\emph{Línea 2}");
  assert.equal(getVisualField(custom, "title"), null);
  assert.equal(setVisualField(custom, "title", "Otro título"), custom);
  assert.equal(getVisualField(custom, "layout"), "left");
});

test("merges only the three generated calculation blocks", () => {
  const original = setVisualField(template, "title", "Verificación matriz");
  const edited = original.replace("\\sectionlabel{Método y alcance}", "\\sectionlabel{Revisión técnica}");
  const generated = template.replace("@@RESULT_ROWS@@", "velocidad actualizada")
    .replace("@@INPUT_ROWS@@", "diámetro 280")
    .replace("@@INTERMEDIATE@@", "4,2000")
    .replace("@@RESISTANCE@@", "0,64840984");
  const merged = replaceGeneratedSections(edited, generated);
  assert.ok(merged.includes("velocidad actualizada"));
  assert.ok(merged.includes("diámetro 280"));
  assert.ok(merged.includes("4,2000"));
  assert.ok(merged.includes("\\sectionlabel{Revisión técnica}"));
  assert.equal(getVisualField(merged, "title"), "Verificación matriz");
});

test("refuses an ambiguous or missing generated section without replacing the draft", () => {
  assert.equal(replaceGeneratedSections(template.replace("% MAELSTROM:RESULTADOS:FIN", ""), template), null);
  assert.equal(replaceGeneratedSections(template + "\n% MAELSTROM:ENTRADAS:INICIO\n", template), null);
});
