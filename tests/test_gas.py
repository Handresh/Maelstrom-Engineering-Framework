import math
import unittest

from maelstrom.gas import DEMO, InputError, calculate


class GasTests(unittest.TestCase):
    def test_synthetic_case_against_reference_values(self):
        result = calculate(DEMO)
        self.assertAlmostEqual(result["intermediate_bar_abs"], 3.81)
        self.assertAlmostEqual(result["principal"]["inlet_bar_abs"], 3.858869, places=6)
        self.assertAlmostEqual(result["branch"]["outlet_bar_abs"], 3.806735, places=6)
        self.assertAlmostEqual(result["principal"]["velocity_ms"], 10.457330, places=6)
        self.assertAlmostEqual(result["branch"]["velocity_ms"], 9.893068, places=6)

    def test_threshold_is_strict_and_does_not_change_hydraulics(self):
        initial = calculate(DEMO)
        velocity = initial["principal"]["velocity_ms"]
        modified = calculate({**DEMO, "velocity_limit_ms": velocity})
        self.assertEqual(modified["principal"]["velocity_ms"], velocity)
        self.assertFalse(modified["principal"]["below_threshold"])

    def test_invalid_values(self):
        for key, value in [
            ("temperature_k", 0), ("relative_density", math.nan),
            ("viscosity_cp", math.inf), ("pcs_mj_m3", True),
            ("branch_length_m", "18"), ("principal_diameter_mm", 10**400),
            ("intermediate_barg", -1),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises(InputError):
                calculate({**DEMO, key: value})

    def test_missing_field(self):
        with self.assertRaisesRegex(InputError, "todos los campos"):
            calculate({})

    def test_branch_demand_cannot_exceed_total(self):
        with self.assertRaisesRegex(InputError, "potencia del ramal"):
            calculate({**DEMO, "branch_kw": DEMO["principal_kw"] + 1})

    def test_branch_with_no_real_positive_outlet(self):
        with self.assertRaisesRegex(InputError, "presión de salida"):
            calculate({**DEMO, "branch_length_m": 100000})


if __name__ == "__main__":
    unittest.main()
