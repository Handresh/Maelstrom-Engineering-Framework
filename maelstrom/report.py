"""Render the self-contained LaTeX review copy from calculated values."""

from importlib.resources import files

from . import __version__
from .gas import FIELDS, SCOPE


_ESCAPES = str.maketrans({
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%",
    "$": r"\$", "&": r"\&", "#": r"\#", "_": r"\_", "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}", "³": r"\textsuperscript{3}", "—": "---",
})


def _number(value, places):
    return f"{value:,.{places}f}".replace(",", r"\,").replace(".", ",")


def _row(*values):
    return " & ".join(values) + r" \\"


def render_tex(result):
    """Return the same source for the download and both PDF compilers."""
    principal, branch = result["principal"], result["branch"]
    metrics = (
        ("Presión de entrada (bar abs.)", "inlet_bar_abs", 4),
        ("Presión de salida (bar abs.)", "outlet_bar_abs", 4),
        ("Pérdida de presión (kPa)", "loss_kpa", 3),
        ("Caudal de referencia (m³/h)", "flow_m3_h", 1),
        ("Velocidad (m/s)", "velocity_ms", 2),
    )
    results = [_row(label.translate(_ESCAPES), _number(principal[key], places),
                    _number(branch[key], places)) for label, key, places in metrics]
    status = ["Bajo el umbral" if segment["below_threshold"] else "Revisar"
              for segment in (principal, branch)]
    results.append(_row("Comparación con el umbral", *status))
    data = result["inputs"]
    inputs = [
        _row(label.translate(_ESCAPES), repr(data[key]).replace(".", ","),
             unit.translate(_ESCAPES))
        for key, (label, unit) in FIELDS.items()
    ]
    values = {
        "APP_VERSION": __version__,
        "MODEL_VERSION": result["model_version"].translate(_ESCAPES),
        "RESULT_ROWS": "\n".join(results),
        "INPUT_ROWS": "\n".join(inputs),
        "INTERMEDIATE": _number(result["intermediate_bar_abs"], 4),
        "RESISTANCE": _number(result["resistance_factor"], 8),
        "SCOPE": "\n".join(note.translate(_ESCAPES) + r"\par" for note in SCOPE),
    }
    document = files("maelstrom").joinpath("memoria.tex").read_text(encoding="utf-8")
    for name, value in values.items():
        document = document.replace(f"@@{name}@@", value)
    return document
