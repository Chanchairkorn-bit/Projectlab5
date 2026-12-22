"""Automated checks for Lab 06 (FET families x bias methods, stdlib unittest only).

Run with:  py -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ee_cases import CASES, run_all, run_limits  # noqa: E402
from src.fet_device import DMOS, EMOS, JFET, FETDevice, ModelError  # noqa: E402
from src.fetbias import (  # noqa: E402
    CUTOFF,
    DIVIDER,
    FEEDBACK,
    FIXED,
    INVALID,
    OHMIC,
    SATURATION,
    SELF,
    BiasSpec,
    analytic_roots,
    solve_q,
    sweep,
)
from src.fetweb import _solve_form, preset_form, visible_fields  # noqa: E402


class ReferenceCaseTests(unittest.TestCase):
    """EE01-EE09: the nine required cases must match their hand calculations."""

    def test_all_nine_cases_pass(self) -> None:
        cases = run_all()
        self.assertEqual(len(cases), 9)
        for case in cases:
            with self.subTest(case=case.case_id):
                self.assertTrue(case.passed, f"{case.case_id} failed: {case.observed}")

    def test_limit_cases_pass(self) -> None:
        limits = run_limits()
        self.assertEqual(len(limits), 5)
        for case in limits:
            with self.subTest(case=case.case_id):
                self.assertTrue(case.passed, f"{case.case_id} failed: {case.observed}")

    def test_coverage_matrix(self) -> None:
        pairs = {(c.device.kind, c.spec.method) for c in CASES}
        self.assertEqual(
            pairs,
            {
                (JFET, FIXED), (JFET, SELF), (JFET, DIVIDER),
                (DMOS, FIXED), (DMOS, SELF), (DMOS, DIVIDER),
                (EMOS, FIXED), (EMOS, DIVIDER), (EMOS, FEEDBACK),
            },
        )


class DeviceTests(unittest.TestCase):
    def test_jfet_validation(self) -> None:
        with self.assertRaises(ModelError):
            FETDevice(kind=JFET, idss=8e-3, vp=2.0)
        with self.assertRaises(ModelError):
            FETDevice(kind=JFET, idss=0.0, vp=-4.0)
        with self.assertRaises(ModelError):
            FETDevice(kind=JFET, idss=8e-3, vp=-4.0).id_at(0.5)

    def test_emos_validation(self) -> None:
        with self.assertRaises(ModelError):
            FETDevice(kind=EMOS, vt=2.0, k=0.0)
        with self.assertRaises(ModelError):
            FETDevice(kind=EMOS, vt=-1.0, k=1e-3)

    def test_emos_threshold(self) -> None:
        device = FETDevice(kind=EMOS, vt=2.0, k=1e-3)
        self.assertEqual(device.id_at(2.0), 0.0)
        self.assertEqual(device.id_at(1.0), 0.0)
        self.assertAlmostEqual(device.id_at(4.0), 4e-3, places=12)

    def test_dmos_positive_vgs_allowed(self) -> None:
        device = FETDevice(kind=DMOS, idss=8e-3, vp=-4.0)
        self.assertAlmostEqual(device.id_at(1.0), 12.5e-3, places=12)  # EE04
        self.assertAlmostEqual(device.id_at(-2.0), 2e-3, places=12)

    def test_each_family_has_distinct_symbol_label(self) -> None:
        self.assertEqual(FETDevice(kind=JFET).short_label, "JFET")
        self.assertEqual(FETDevice(kind=DMOS).short_label, "d-MOSFET")
        self.assertEqual(FETDevice(kind=EMOS).short_label, "e-MOSFET")


class BiasSpecTests(unittest.TestCase):
    def test_invalid_inputs_rejected(self) -> None:
        jfet = FETDevice(kind=JFET, idss=8e-3, vp=-4.0)
        bad_specs = [
            lambda: BiasSpec(method=SELF, vdd=0.0, rd=2e3, rs=1e3),
            lambda: BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=-1.0),
            lambda: BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=0.0),
            lambda: BiasSpec(method=DIVIDER, vdd=15.0, rd=2e3, rs=1e3, r1=0.0, r2=100e3),
            lambda: BiasSpec(method=FEEDBACK, vdd=15.0, rd=0.0),
            lambda: BiasSpec(method="bogus", vdd=15.0, rd=2e3),
        ]
        for make_spec in bad_specs:
            with self.subTest(spec=make_spec), self.assertRaises(ModelError):
                solve_q(jfet, make_spec())

    def test_bias_lines(self) -> None:
        self.assertEqual(BiasSpec(method=FIXED, vdd=15.0, rd=2e3, vgg=-2.0).a, -2.0)
        self.assertEqual(BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=1e3).a, 0.0)
        self.assertAlmostEqual(BiasSpec(method=DIVIDER, vdd=15.0, rd=2e3, rs=1e3, r1=400e3, r2=100e3).a, 3.0)
        fb = BiasSpec(method=FEEDBACK, vdd=12.0, rd=2e3)
        self.assertEqual((fb.a, fb.b), (12.0, 2e3))


class SolverTests(unittest.TestCase):
    def test_residuals_are_zero_for_all_reference_cases(self) -> None:
        for case in CASES:
            point = solve_q(case.device, case.spec)
            with self.subTest(case=case.case_id):
                self.assertEqual(point.status, SATURATION)
                self.assertTrue(point.model_applicable)
                self.assertLess(abs(point.residual_device), 1e-12)
                self.assertLess(abs(point.residual_bias), 1e-12)
                # node voltages are consistent with IDQ
                self.assertAlmostEqual(point.vgsq, point.vg - point.vs, places=12)
                self.assertAlmostEqual(point.vdsq, point.vd - point.vs, places=12)
                self.assertAlmostEqual(point.vs, point.idq * case.spec.rs, places=12)
                self.assertAlmostEqual(point.vd, case.spec.vdd - point.idq * case.spec.rd, places=12)

    def test_ee03_rejected_root_is_reported(self) -> None:
        case = next(c for c in CASES if c.case_id == "EE03")
        roots = analytic_roots(case.device, case.spec)
        accepted = [r for r in roots if r.accepted]
        rejected = [r for r in roots if not r.accepted]
        self.assertEqual(len(accepted), 1)
        self.assertEqual(len(rejected), 1)
        self.assertAlmostEqual(accepted[0].vgs, -1.1270, places=3)
        self.assertLess(rejected[0].vgs, case.device.vp)
        self.assertIn("outside the model window", rejected[0].reason)

    def test_ee06_positive_vgs_on_dmos(self) -> None:
        case = next(c for c in CASES if c.case_id == "EE06")
        point = solve_q(case.device, case.spec)
        self.assertGreater(point.vgsq, 0.0)
        self.assertTrue(any(w.startswith("W8") for w in point.warnings))  # gate junction warning

    def test_cutoff_is_not_called_valid(self) -> None:
        point = solve_q(
            FETDevice(kind=EMOS, vt=2.0, k=1e-3),
            BiasSpec(method=FIXED, vdd=15.0, rd=2e3, vgg=1.5),
        )
        self.assertEqual(point.status, CUTOFF)
        self.assertFalse(point.model_applicable)
        self.assertEqual(point.idq, 0.0)

    def test_region_fail_is_not_called_valid(self) -> None:
        point = solve_q(
            FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
            BiasSpec(method=SELF, vdd=6.0, rd=2e3, rs=1e3),
        )
        self.assertEqual(point.status, OHMIC)
        self.assertFalse(point.model_applicable)
        self.assertTrue(any(w.startswith("W3") for w in point.warnings))

    def test_jfet_positive_gate_is_invalid(self) -> None:
        point = solve_q(
            FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
            BiasSpec(method=FIXED, vdd=15.0, rd=2e3, vgg=2.0),
        )
        self.assertEqual(point.status, INVALID)
        self.assertFalse(point.model_applicable)
        self.assertTrue(any(w.startswith("W7") for w in point.warnings))

    def test_emos_self_bias_warns(self) -> None:
        point = solve_q(
            FETDevice(kind=EMOS, vt=2.0, k=1e-3),
            BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=1e3),
        )
        self.assertTrue(any(w.startswith("W9") for w in point.warnings))

    def test_steps_are_populated(self) -> None:
        point = solve_q(CASES[1].device, CASES[1].spec)
        text = "\n".join(point.steps())
        self.assertIn("IDSS * (1 - VGS/VP)^2", text)
        self.assertIn("VGSQ", text)
        self.assertIn("VDSQ", text)


class SweepTests(unittest.TestCase):
    def test_rs_sweep_moves_q_in_the_right_direction(self) -> None:
        case = next(c for c in CASES if c.case_id == "EE02")
        rows = sweep(case.device, case.spec, "rs", [0.5e3, 1e3, 1.5e3])
        currents = [point.idq for _, point in rows]
        self.assertGreater(currents[0], currents[1])
        self.assertGreater(currents[1], currents[2])
        self.assertAlmostEqual(currents[1], 2e-3, places=9)

    def test_vdd_sweep_moves_vdsq(self) -> None:
        case = next(c for c in CASES if c.case_id == "EE02")
        rows = sweep(case.device, case.spec, "vdd", [12.0, 15.0, 18.0])
        vds = [point.vdsq for _, point in rows]
        self.assertLess(vds[0], vds[1])
        self.assertLess(vds[1], vds[2])

    def test_rg_has_no_dc_effect(self) -> None:
        device = FETDevice(kind=JFET, idss=8e-3, vp=-4.0)
        low = solve_q(device, BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=1e3, rg=1e3))
        high = solve_q(device, BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=1e3, rg=100e6))
        self.assertAlmostEqual(low.idq, high.idq, places=12)
        self.assertAlmostEqual(low.vgsq, high.vgsq, places=12)
        self.assertAlmostEqual(low.vdsq, high.vdsq, places=12)


class WebLogicTests(unittest.TestCase):
    def test_visible_fields_hide_rs_for_fixed_and_feedback(self) -> None:
        self.assertNotIn("rs", visible_fields(JFET, FIXED))
        self.assertNotIn("rs", visible_fields(EMOS, FEEDBACK))
        self.assertIn("rs", visible_fields(JFET, SELF))
        self.assertIn("rs", visible_fields(EMOS, DIVIDER))
        self.assertIn("r1", visible_fields(EMOS, DIVIDER))
        self.assertNotIn("r1", visible_fields(JFET, SELF))

    def test_ee02_page_solves_valid(self) -> None:
        status, page = _solve_form(preset_form("EE02"))
        self.assertEqual(status, 200)
        self.assertIn("MODEL_VALID", page)
        self.assertIn("2 mA", page)
        self.assertIn("data:image/png;base64,", page)

    def test_cutoff_page(self) -> None:
        status, page = _solve_form(
            {
                "device": "emos", "method": "fixed", "vdd": "15", "vdd_unit": "v",
                "rd": "2", "rd_unit": "kohm", "vgg": "1.5", "vgg_unit": "v",
                "vt": "2", "vt_unit": "v", "k": "1", "k_unit": "ma_per_v2",
            }
        )
        self.assertEqual(status, 200)
        self.assertIn("CUTOFF", page)
        self.assertIn("0 mA", page)

    def test_bad_input_returns_400(self) -> None:
        status, page = _solve_form(
            {
                "device": "jfet", "method": "self", "vdd": "15", "rd": "2",
                "rs": "1", "idss": "8", "vp": "2",
            }
        )
        self.assertEqual(status, 400)
        self.assertIn("VP must be", page)


if __name__ == "__main__":
    unittest.main()
