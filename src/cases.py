"""Validation cases J1-J7 with hand-calculated expectations.

The expected column is what the Lab 05 handout / manual calculation says.
The observed column is what this program actually returns at run time.
Nothing is reported as PASS unless both agree to a relative tolerance.
"""

from __future__ import annotations

from dataclasses import dataclass

from .bias import OHMIC, SATURATION, solve
from .jfet_model import JFET, ModelError

REL_TOL = 1e-6


@dataclass
class CaseResult:
    case_id: str
    name: str
    given: str
    expected: str
    observed: str
    passed: bool


def _close(observed: float, expected: float, rel_tol: float = REL_TOL, abs_tol: float = 0.0) -> bool:
    """Compare with a relative tolerance plus an optional absolute floor.

    The absolute floor matters for expected values of exactly zero: bisection
    round-off leaves ~1e-12 V on VDS when VDD - ID*(RD+RS) cancels out.
    """
    return abs(observed - expected) <= max(rel_tol * abs(expected), abs_tol)


def run_all() -> list[CaseResult]:
    j1 = JFET(idss=8e-3, vp=-4.0)
    j4 = solve(j1, vdd=15.0, rd=2e3, rs=1e3)
    j5 = solve(j1, vdd=6.0, rd=2e3, rs=1e3)
    j7_device = JFET(idss=10e-3, vp=-8.0)
    j7 = solve(j7_device, vdd=16.0, rd=2e3, rs=0.0, vgg=2.0)

    cases: list[CaseResult] = []

    # J1 ------------------------------------------------------------------
    observed = j1.id_at(0.0)
    cases.append(
        CaseResult(
            case_id="J1",
            name="VGS = 0 V gives ID = IDSS",
            given="IDSS = 8 mA, VP = -4 V, VGS = 0 V",
            expected="ID = 8 mA",
            observed=f"ID = {observed * 1e3:.6f} mA",
            passed=_close(observed, 8e-3),
        )
    )

    # J2 ------------------------------------------------------------------
    observed = j1.id_at(j1.vp)
    cases.append(
        CaseResult(
            case_id="J2",
            name="VGS = VP gives cutoff",
            given="IDSS = 8 mA, VP = -4 V, VGS = -4 V",
            expected="ID = 0 A (cutoff)",
            observed=f"ID = {observed * 1e9:.6f} nA",
            passed=abs(observed) < 1e-12,
        )
    )

    # J3 ------------------------------------------------------------------
    expected = 8e-3 * (1.0 - (-2.0) / -4.0) ** 2
    observed = j1.id_at(-2.0)
    cases.append(
        CaseResult(
            case_id="J3",
            name="Shockley at VGS = -2 V",
            given="IDSS = 8 mA, VP = -4 V, VGS = -2 V",
            expected=f"ID = {expected * 1e3:.4f} mA",
            observed=f"ID = {observed * 1e3:.6f} mA",
            passed=_close(observed, expected),
        )
    )

    # J4 ------------------------------------------------------------------
    ok4 = (
        _close(j4.idq, 2e-3)
        and _close(j4.vgsq, -2.0)
        and _close(j4.vdsq, 9.0)
        and _close(j4.vds_sat_min, 2.0)
        and j4.region == SATURATION
        and abs(j4.residual_shockley) < 1e-12
        and abs(j4.residual_bias) < 1e-12
    )
    cases.append(
        CaseResult(
            case_id="J4",
            name="Self-bias Q-point (VDD = 15 V)",
            given="VDD = 15 V, RD = 2 kohm, RS = 1 kohm, IDSS = 8 mA, VP = -4 V",
            expected="IDQ = 2 mA, VGSQ = -2 V, VDSQ = 9 V, VDS(sat) = 2 V, SATURATION",
            observed=(
                f"IDQ = {j4.idq * 1e3:.6f} mA, VGSQ = {j4.vgsq:.4f} V, VDSQ = {j4.vdsq:.4f} V, "
                f"VDS(sat) = {j4.vds_sat_min:.4f} V, {j4.region.upper()}"
            ),
            passed=ok4,
        )
    )

    # J5 ------------------------------------------------------------------
    ok5 = (
        _close(j5.idq, 2e-3, abs_tol=1e-9)
        and _close(j5.vdsq, 0.0, abs_tol=1e-6)
        and j5.region == OHMIC
        and any(w.startswith("W3") for w in j5.warnings)
    )
    cases.append(
        CaseResult(
            case_id="J5",
            name="Low supply -> ohmic warning",
            given="VDD = 6 V, RD = 2 kohm, RS = 1 kohm, IDSS = 8 mA, VP = -4 V",
            expected="IDQ = 2 mA, VDSQ = 0 V < VDS(sat) = 2 V -> OHMIC + warning W3",
            observed=(
                f"IDQ = {j5.idq * 1e3:.6f} mA, VDSQ = {j5.vdsq:.4f} V, {j5.region.upper()}, "
                f"warnings = {len(j5.warnings)}"
            ),
            passed=ok5,
        )
    )

    # J6 ------------------------------------------------------------------
    errors: list[str] = []
    for kwargs, vgs in (({"idss": 8e-3, "vp": 2.0}, None), ({"idss": 8e-3, "vp": -4.0}, 1.0)):
        try:
            if vgs is None:
                JFET(**kwargs)
            else:
                JFET(**kwargs).id_at(vgs)
        except ModelError as exc:
            errors.append(str(exc))
    cases.append(
        CaseResult(
            case_id="J6",
            name="Invalid parameters are rejected",
            given="VP = +2 V  and  VGS = +1 V",
            expected="ModelError / validation message for both inputs",
            observed=f"{len(errors)}/2 inputs rejected with ModelError",
            passed=len(errors) == 2,
        )
    )

    # J7 ------------------------------------------------------------------
    ok7 = (
        _close(j7.idq, 5.625e-3, abs_tol=1e-9)
        and _close(j7.vgsq, -2.0)
        and _close(j7.vdsq, 4.75)
        and _close(j7.vds_sat_min, 6.0)
        and j7.region == OHMIC
        and any(w.startswith("W3") for w in j7.warnings)
    )
    cases.append(
        CaseResult(
            case_id="J7",
            name="Fixed gate bias (VGG = 2 V) is ohmic",
            given="VDD = 16 V, RD = 2 kohm, RS = 0, VGG = 2 V, IDSS = 10 mA, VP = -8 V",
            expected="IDQ = 5.625 mA, VGSQ = -2 V, VDSQ = 4.75 V, VDS(sat) = 6 V -> OHMIC + W3",
            observed=(
                f"IDQ = {j7.idq * 1e3:.6f} mA, VGSQ = {j7.vgsq:.4f} V, VDSQ = {j7.vdsq:.4f} V, "
                f"VDS(sat) = {j7.vds_sat_min:.4f} V, {j7.region.upper()}, warnings = {len(j7.warnings)}"
            ),
            passed=ok7,
        )
    )

    return cases
