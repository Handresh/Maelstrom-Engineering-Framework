const generatedSections = ["RESULTADOS", "ENTRADAS", "CONEXION"];
const textMacro = { title: "MstmTitle", subtitle: "MstmSubtitle", note: "MstmNote" };
const escapeSequences = new Map([
  ["\\", "\\textbackslash{}"], ["{", "\\{"], ["}", "\\}"], ["%", "\\%"], ["$", "\\$"],
  ["&", "\\&"], ["#", "\\#"], ["_", "\\_"], ["^", "\\textasciicircum{}"],
  ["~", "\\textasciitilde{}"], ["\n", "\\par{}"],
]);

function escapeText(value) {
  return Array.from(value, (char) => escapeSequences.get(char) ?? char).join("");
}

function plainText(value) {
  let decoded = "";
  for (let position = 0; position < value.length;) {
    const char = value[position];
    if (char === "\\") {
      const escaped = [...escapeSequences].find(([, token]) => value.startsWith(token, position));
      if (!escaped) return null;
      decoded += escaped[0];
      position += escaped[1].length;
    } else {
      if (escapeSequences.has(char)) return null;
      decoded += char;
      position += 1;
    }
  }
  return decoded;
}

function fieldPattern(field) {
  if (field === "color") return /^(\\definecolor\{MaelstromGreen\}\{HTML\}\{)([0-9A-Fa-f]{6})(\})$/gm;
  const macro = field === "layout" ? "MstmCoverAlign" : textMacro[field];
  return new RegExp("^(\\\\newcommand\\{\\\\" + macro + "\\}\\{)([^\\r\\n]*)(\\})$", "gm");
}

export function getVisualField(source, field) {
  const [match, duplicate] = source.matchAll(fieldPattern(field));
  if (!match || duplicate) return null;
  const value = match[2];
  if (field === "color") return "#" + value.toLowerCase();
  if (field === "layout") {
    if (value === "\\centering") return "center";
    if (value === "\\raggedright") return "left";
    return null;
  }
  return plainText(value);
}

export function setVisualField(source, field, value) {
  if (getVisualField(source, field) === null) return source;
  let content = escapeText(value);
  if (field === "color") {
    if (!/^#[0-9a-f]{6}$/i.test(value)) return source;
    content = value.slice(1).toUpperCase();
  }
  if (field === "layout") {
    if (value !== "left" && value !== "center") return source;
    content = value === "center" ? "\\centering" : "\\raggedright";
  }
  return source.replace(fieldPattern(field), (_, start, _old, end) => start + content + end);
}

export function replaceGeneratedSections(source, generated) {
  let next = source;
  for (const section of generatedSections) {
    const start = "% MAELSTROM:" + section + ":INICIO";
    const end = "% MAELSTROM:" + section + ":FIN";
    const pattern = new RegExp("^" + start + "\\r?\\n[\\s\\S]*?^" + end + "(?=\\r?$)", "gm");
    const [block, duplicate] = next.matchAll(pattern);
    const [replacement, ambiguous] = generated.matchAll(pattern);
    if (!block || duplicate || !replacement || ambiguous ||
        next.split(start).length !== 2 || next.split(end).length !== 2) return null;
    next = next.slice(0, block.index) + replacement[0] + next.slice(block.index + block[0].length);
  }
  return next;
}
