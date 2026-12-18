"""Entrada para el motor Python ejecutado en un worker del navegador."""

import base64
import json

from .gas import DEMO, InputError, calculate


def respond(action, encoded_inputs):
    if action == "demo":
        return json.dumps({"result": DEMO})
    try:
        result = calculate(json.loads(encoded_inputs))
    except InputError as exc:
        return json.dumps({"error": str(exc)})
    if action == "report":
        from .report import generate_pdf

        result = base64.b64encode(generate_pdf(result)).decode("ascii")
    return json.dumps({"result": result}, allow_nan=False)
