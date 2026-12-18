"""Modelo hidráulico demostrativo para una matriz y un ramal de gas."""

import math


MODEL_VERSION = "gas-p0.1"

FIELDS = {
    "principal_kw": ("Potencia de la matriz", "kW"),
    "principal_diameter_mm": ("Diámetro interior de la matriz", "mm"),
    "principal_length_m": ("Longitud de la matriz", "m"),
    "branch_kw": ("Potencia del ramal", "kW"),
    "branch_diameter_mm": ("Diámetro interior del ramal", "mm"),
    "branch_length_m": ("Longitud del ramal", "m"),
    "intermediate_barg": ("Presión intermedia manométrica", "bar(g)"),
    "atmospheric_bar": ("Presión atmosférica", "bar"),
    "pcs_mj_m3": ("Poder calorífico superior", "MJ/m³"),
    "relative_density": ("Densidad relativa", "—"),
    "viscosity_cp": ("Viscosidad", "cP"),
    "temperature_k": ("Temperatura", "K"),
    "velocity_limit_ms": ("Umbral del escenario", "m/s"),
}

DEMO = {
    "principal_kw": 65000,
    "principal_diameter_mm": 240,
    "principal_length_m": 420,
    "branch_kw": 24000,
    "branch_diameter_mm": 150,
    "branch_length_m": 18,
    "intermediate_barg": 2.8,
    "atmospheric_bar": 1.01,
    "pcs_mj_m3": 38,
    "relative_density": 0.63,
    "viscosity_cp": 0.011,
    "temperature_k": 298,
    "velocity_limit_ms": 25,
}

SCOPE = (
    "Demostración interna. Modelo limitado a una matriz y un ramal aguas arriba del tren de gas.",
    "Se adopta Y = 1 y se omite la corrección por altura. El umbral es un dato del escenario.",
    "La emisión para diseño requiere revisión de hipótesis, unidades y normativa aplicable.",
)


class InputError(ValueError):
    """Los datos o el escenario quedan fuera del dominio del modelo."""


def _validate(payload):
    if not isinstance(payload, dict) or payload.keys() != FIELDS.keys():
        raise InputError("El escenario debe incluir todos los campos de cálculo.")

    values = {}
    for key, (label, _) in FIELDS.items():
        value = payload[key]
        if type(value) not in (int, float):
            raise InputError(f"{label} debe ser un número finito.")
        try:
            value = float(value)
        except OverflowError as exc:
            raise InputError(f"{label} debe ser un número finito.") from exc
        if not math.isfinite(value):
            raise InputError(f"{label} debe ser un número finito.")
        if key == "intermediate_barg":
            if value < 0:
                raise InputError(f"{label} debe ser cero o positiva.")
        elif value <= 0:
            raise InputError(f"{label} debe ser mayor que cero.")
        values[key] = value
    if values["branch_kw"] > values["principal_kw"]:
        raise InputError("La potencia del ramal debe ser menor o igual a la de la matriz.")
    return values


def _segment(data, prefix, resistance, pressure, *, upstream):
    diameter = data[f"{prefix}_diameter_mm"]
    length = data[f"{prefix}_length_m"]
    demand = data[f"{prefix}_kw"]
    diameter_factor = diameter**2.623
    gradient = (demand / (0.0345 * diameter_factor * data["pcs_mj_m3"])) ** (1 / 0.541)
    squared_difference = gradient * resistance * length

    if upstream:
        p_in = math.sqrt(pressure**2 + squared_difference)
        p_out = pressure
    else:
        squared_outlet = pressure**2 - squared_difference
        if squared_outlet <= 0:
            raise InputError("El escenario no da una presión de salida positiva en el ramal.")
        p_in = pressure
        p_out = math.sqrt(squared_outlet)

    # Evaluate the pressure difference without subtracting nearly equal values.
    flow = 0.12426 * diameter_factor * gradient**0.541
    velocity = 1.25 * flow * data["temperature_k"] / (p_out * diameter**2)
    loss = 100 * squared_difference / (p_in + p_out)
    if not all(math.isfinite(value) and value > 0 for value in (p_in, p_out, flow, velocity, loss)):
        raise InputError("Las entradas exceden el rango numérico del modelo.")
    return {
        "inlet_bar_abs": p_in,
        "outlet_bar_abs": p_out,
        "loss_kpa": loss,
        "flow_m3_h": flow,
        "velocity_ms": velocity,
        "below_threshold": velocity < data["velocity_limit_ms"],
    }


def calculate(payload):
    """Return inputs and results with full precision for the UI and report."""
    data = _validate(payload)
    try:
        density = data["relative_density"]
        resistance = 0.00639 * density * data["temperature_k"] * (data["viscosity_cp"] / density) ** 0.152
        pressure = data["intermediate_barg"] + data["atmospheric_bar"]
        principal = _segment(data, "principal", resistance, pressure, upstream=True)
        branch = _segment(data, "branch", resistance, pressure, upstream=False)
    except (OverflowError, ZeroDivisionError) as exc:
        raise InputError("Las entradas exceden el rango numérico del modelo.") from exc
    return {
        "model_version": MODEL_VERSION,
        "inputs": data,
        "intermediate_bar_abs": pressure,
        "resistance_factor": resistance,
        "principal": principal,
        "branch": branch,
    }
