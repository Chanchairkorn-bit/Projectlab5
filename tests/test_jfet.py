"""Automated checks for the JFET analyzer (stdlib unittest, no extra deps).

Run with:  py -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.bias import CUTOFF, OHMIC, SATURATION, solve  # noqa: E402
from src.cases import run_all  # noqa: E402
from src.jfet_model import JFET, ModelError  # noqa: E402
from src.units import CURRENT_UNITS, RESISTANCE_UNITS, to_si  # noqa: E402


class ValidationCaseTests(unittest.TestCase):
    """J1-J7: every case must pass against its hand calculation."""

    def test_all_cases_pass(self) -> None:
        for case in run_all():
            with self.subTest(case=case.case_id):
                self.assertTrue(case.passed, f"{case.case_id} failed: {case.observed}")


class ModelTests(unittest.TestCase):
    def test_idss_at_zero_vgs(self) -> None:
        self.assertAlmostEqual(JFET(8e-3, -4.0).id_at(0.0), 8e-3, places=12)

    def test_cutoff_below_vp(self) -> None:
        self.assertEqual(JFET(8e-3, -4.0).id_at(-4.0), 0.0)
        self.assertEqual(JFET(8e-3, -4.0).id_at(-6.0), 0.0)

    def test_forward_bias_rejected(self) -> None:
        with self.assertRaises(ModelError):
            JFET(8e-3, -4.0).id_at(0.5)

    def test_positive_vp_rejected(self) -> None:
        with self.assertRaises(ModelError):
            JFET(8e-3, 2.0)

    def test_zero_idss_rejected(self) -> None:
        with self.assertRaises(ModelError):
            JFET(0.0, -4.0)

    def test_transfer_table_endpoints(self) -> None:
        rows = JFET(8e-3, -4.0).transfer_table(201)
        self.assertEqual(len(rows), 201)
        self.assertAlmostEqual(rows[0][0], -4.0, places=12)
        self.assertAlmostEqual(rows[0][1], 0.0, places=15)
        self.assertAlmostEqual(rows[-1][0], 0.0, places=12)
        self.assertAlmostEqual(rows[-1][1], 8e-3, places=12)


class BiasTests(unittest.TestCase):
    def test_self_bias_requires_region_check(self) -> None:
        result = solve(JFET(8e-3, -4.0), 15.0, 2e3, 1e3)
        self.assertEqual(result.region, SATURATION)
        self.assertAlmostEqual(result.idq, 2e-3, places=9)
        self.assertAlmostEqual(result.vgsq, -2.0, places=9)
        self.assertAlmostEqual(result.vdsq, 9.0, places=9)
        self.assertAlmostEqual(result.vds_sat_min, 2.0, places=9)

    def test_low_supply_flags_ohmic(self) -> None:
        result = solve(JFET(8e-3, -4.0), 6.0, 2e3, 1e3)
        self.assertEqual(result.region, OHMIC)
        self.assertTrue(any(w.startswith("W3") for w in result.warnings))

    def test_cutoff_region(self) -> None:
        result = solve(JFET(8e-3, -4.0), 15.0, 2e3, 10e3, vgg=4.0)
        self.assertEqual(result.region, CUTOFF)
        self.assertAlmostEqual(result.idq, 0.0, places=15)

    def test_residuals_are_zero(self) -> None:
        result = solve(JFET(10e-3, -8.0), 16.0, 2e3, 0.0, vgg=2.0)
        self.assertAlmostEqual(result.residual_shockley, 0.0, places=12)
        self.assertAlmostEqual(result.residual_bias, 0.0, places=12)

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(ModelError):
            solve(JFET(8e-3, -4.0), 0.0, 2e3, 1e3)
        with self.assertRaises(ModelError):
            solve(JFET(8e-3, -4.0), 15.0, -2e3, 1e3)
        with self.assertRaises(ModelError):
            solve(JFET(8e-3, -4.0), 15.0, 2e3, 1e3, vgg=-1.0)


class UnitTests(unittest.TestCase):
    def test_current_units(self) -> None:
        self.assertAlmostEqual(to_si(8, "ma", CURRENT_UNITS, "IDSS"), 8e-3, places=12)
        self.assertAlmostEqual(to_si(500, "uA", CURRENT_UNITS, "IDSS"), 5e-4, places=12)
        self.assertAlmostEqual(to_si(0.008, "A", CURRENT_UNITS, "IDSS"), 8e-3, places=12)
        self.assertAlmostEqual(to_si(8, "\u00b5A", CURRENT_UNITS, "IDSS"), 8e-6, places=12)

    def test_resistance_units(self) -> None:
        self.assertAlmostEqual(to_si(2, "kohm", RESISTANCE_UNITS, "RD"), 2e3, places=9)
        self.assertAlmostEqual(to_si(1, "Mohm", RESISTANCE_UNITS, "RG"), 1e6, places=3)

    def test_mohm_not_milli_ohm(self) -> None:
        # "mohm" means mega-ohm here; a 2 ohm resistor must be written --rd 2 --rd-unit ohm
        self.assertGreater(to_si(1, "mohm", RESISTANCE_UNITS, "RG"), 1e5)


if __name__ == "__main__":
    unittest.main()
