"""Entrada para el motor Python ejecutado en un worker del navegador."""

import json

from .gas import DEMO, InputError, calculate
from .report import render_tex


def respond(action, encoded_inputs):
    if action == "demo":
        return json.dumps({"result": DEMO})
    try:
        result = calculate(json.loads(encoded_inputs))
    except InputError as exc:
        return json.dumps({"error": str(exc)})
    if action == "tex":
        result = render_tex(result)
    return json.dumps({"result": result}, allow_nan=False)
