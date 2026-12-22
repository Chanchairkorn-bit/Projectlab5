"""EE01-EE09 reference cases with hand-calculated expectations (Lab 06).

The expected column is the value obtained from the textbook equations by
hand; the observed column is what this program returns.  Nothing is reported
as PASS unless both agree to a relative tolerance, so the table doubles as the
"Equation Consistency" and "Coverage" evidence the handout asks for.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .fet_device import DMOS, EMOS, JFET, FETDevice, ModelError
from .fetbias import (
    CUTOFF,
    DIVIDER,
    FEEDBACK,
    FIXED,
    INVALID,
    OHMIC,
    SATURATION,
    SELF,
    BiasSpec,
    QPoint,
    solve_q,
)

REL_TOL = 1e-4


@dataclass
class CaseResult:
    case_id: str
    name: str
    device: str
    method: str
    given: str
    expected: str
    observed: str
    passed: bool
    point: QPoint | None = None


@dataclass(frozen=True)
class CaseSpec:
    """One required device/bias pair with its reference values."""

    case_id: str
    name: str
    device: FETDevice
    spec: BiasSpec
    expect_idq_ma: float
    expect_vgsq: float
    expect_vdsq: float
    expect_status: str = SATURATION
    expect_vg: float | None = None
    expect_vs: float | None = None
    expect_vd: float | None = None
    notes: str = ""


def _close(observed: float, expected: float, abs_tol: float = 1e-9) -> bool:
    return abs(observed - expected) <= max(REL_TOL * abs(expected), abs_tol)


def _given(device: FETDevice, spec: BiasSpec) -> str:
    parts = [f"VDD = {spec.vdd:g} V", f"RD = {spec.rd / 1e3:g} kohm"]
    if spec.method in (FIXED, SELF, DIVIDER, FEEDBACK):
        parts.append(f"RS = {spec.rs / 1e3:g} kohm")
    if spec.method == DIVIDER:
        parts.append(f"R1 = {spec.r1 / 1e3:g} kohm")
        parts.append(f"R2 = {spec.r2 / 1e3:g} kohm")
    if spec.method == FIXED:
        parts.append(f"VGG = {spec.vgg:g} V")
    if device.is_shockley:
        parts.append(f"IDSS = {device.idss * 1e3:g} mA")
        parts.append(f"VP = {device.vp:g} V")
    else:
        parts.append(f"VT = {device.vt:g} V")
        parts.append(f"K = {device.k * 1e3:g} mA/V^2")
    return ", ".join(parts)


CASES: tuple[CaseSpec, ...] = (
    CaseSpec(
        case_id="EE01",
        name="JFET - Fixed bias",
        device=FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
        spec=BiasSpec(method=FIXED, vdd=15.0, rd=2e3, rs=0.0, vgg=-2.0),
        expect_idq_ma=2.0,
        expect_vgsq=-2.0,
        expect_vdsq=11.0,
        expect_vg=-2.0,
        expect_vs=0.0,
        expect_vd=11.0,
        notes="Gate supply sets VGS; a JFET needs a negative VGG.",
    ),
    CaseSpec(
        case_id="EE02",
        name="JFET - Self-bias",
        device=FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
        spec=BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=1e3),
        expect_idq_ma=2.0,
        expect_vgsq=-2.0,
        expect_vdsq=9.0,
        expect_vg=0.0,
        expect_vs=2.0,
        expect_vd=11.0,
        notes="Handout reference case: Shockley meets VGS = -ID*RS at (-2 V, 2 mA).",
    ),
    CaseSpec(
        case_id="EE03",
        name="JFET - Voltage divider",
        device=FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
        spec=BiasSpec(method=DIVIDER, vdd=15.0, rd=1e3, rs=1e3, r1=400e3, r2=100e3),
        expect_idq_ma=4.1270,
        expect_vgsq=-1.1270,
        expect_vdsq=6.7460,
        expect_vg=3.0,
        expect_vs=4.1270,
        expect_vd=10.8730,
        notes="VG = 3 V but VGSQ = -1.13 V; the other quadratic root (-8.87 V) is outside the model.",
    ),
    CaseSpec(
        case_id="EE04",
        name="d-MOSFET - Fixed bias (VGS > 0)",
        device=FETDevice(kind=DMOS, idss=8e-3, vp=-4.0),
        spec=BiasSpec(method=FIXED, vdd=15.0, rd=0.5e3, rs=0.0, vgg=1.0),
        expect_idq_ma=12.5,
        expect_vgsq=1.0,
        expect_vdsq=8.75,
        expect_vg=1.0,
        expect_vs=0.0,
        expect_vd=8.75,
        notes="Depletion MOSFET works with a positive VGS; ID exceeds IDSS.",
    ),
    CaseSpec(
        case_id="EE05",
        name="d-MOSFET - Self-bias",
        device=FETDevice(kind=DMOS, idss=8e-3, vp=-4.0),
        spec=BiasSpec(method=SELF, vdd=15.0, rd=1e3, rs=0.5e3),
        expect_idq_ma=3.0557,
        expect_vgsq=-1.5279,
        expect_vdsq=10.4164,
        expect_vg=0.0,
        expect_vs=1.5279,
        expect_vd=11.9443,
        notes="Chosen values (handout leaves EE05 to the student): RS = 0.5 kohm, RD = 1 kohm.",
    ),
    CaseSpec(
        case_id="EE06",
        name="d-MOSFET - Voltage divider",
        device=FETDevice(kind=DMOS, idss=8e-3, vp=-4.0),
        spec=BiasSpec(method=DIVIDER, vdd=15.0, rd=0.5e3, rs=0.2e3, r1=400e3, r2=100e3),
        expect_idq_ma=11.2660,
        expect_vgsq=0.7468,
        expect_vdsq=7.1138,
        expect_vg=3.0,
        expect_vs=2.2532,
        expect_vd=9.3670,
        notes="Positive VGSQ = 0.75 V; the -18.75 V root is not physical.",
    ),
    CaseSpec(
        case_id="EE07",
        name="e-MOSFET - Fixed bias",
        device=FETDevice(kind=EMOS, vt=2.0, k=1e-3),
        spec=BiasSpec(method=FIXED, vdd=15.0, rd=2e3, rs=0.0, vgg=4.0),
        expect_idq_ma=4.0,
        expect_vgsq=4.0,
        expect_vdsq=7.0,
        expect_vg=4.0,
        expect_vs=0.0,
        expect_vd=7.0,
        notes="Threshold law: ID = K(VGS - VT)^2 = 1 mA/V^2 * (4 - 2)^2.",
    ),
    CaseSpec(
        case_id="EE08",
        name="e-MOSFET - Voltage divider",
        device=FETDevice(kind=EMOS, vt=2.0, k=0.5e-3),
        spec=BiasSpec(method=DIVIDER, vdd=15.0, rd=2e3, rs=0.5e3, r1=200e3, r2=100e3),
        expect_idq_ma=2.0,
        expect_vgsq=4.0,
        expect_vdsq=10.0,
        expect_vg=5.0,
        expect_vs=1.0,
        expect_vd=11.0,
        notes="VG = 5 V, VS = 1 V -> VGSQ = 4 V; the -4 V root is below VT.",
    ),
    CaseSpec(
        case_id="EE09",
        name="e-MOSFET - Drain-to-gate feedback",
        device=FETDevice(kind=EMOS, vt=2.0, k=1e-3),
        spec=BiasSpec(method=FEEDBACK, vdd=12.0, rd=2e3, rs=0.0, rg=1e6),
        expect_idq_ma=4.0,
        expect_vgsq=4.0,
        expect_vdsq=4.0,
        expect_vg=4.0,
        expect_vs=0.0,
        expect_vd=4.0,
        notes="Gate tied to drain: VGSQ = VDSQ = VD by construction; the -0.5 V root is below VT.",
    ),
)


def _status_text(status: str) -> str:
    return {
        SATURATION: "SATURATION",
        OHMIC: "OHMIC",
        CUTOFF: "CUTOFF",
        INVALID: "INPUT INVALID",
    }.get(status, status.upper())


def run_case(case: CaseSpec) -> CaseResult:
    point = solve_q(case.device, case.spec)
    checks = [
        _close(point.idq * 1e3, case.expect_idq_ma, abs_tol=1e-6),
        _close(point.vgsq, case.expect_vgsq, abs_tol=1e-6),
        _close(point.vdsq, case.expect_vdsq, abs_tol=1e-6),
        point.status == case.expect_status,
        abs(point.residual_device) < 1e-12,
        abs(point.residual_bias) < 1e-12,
    ]
    if case.expect_vg is not None:
        checks.append(_close(point.vg, case.expect_vg, abs_tol=1e-6))
    if case.expect_vs is not None:
        checks.append(_close(point.vs, case.expect_vs, abs_tol=1e-6))
    if case.expect_vd is not None:
        checks.append(_close(point.vd, case.expect_vd, abs_tol=1e-6))

    expected = (
        f"IDQ = {case.expect_idq_ma:.4f} mA, VGSQ = {case.expect_vgsq:+.4f} V, "
        f"VDSQ = {case.expect_vdsq:.4f} V, {_status_text(case.expect_status)}"
    )
    observed = (
        f"IDQ = {point.idq * 1e3:.4f} mA, VGSQ = {point.vgsq:+.4f} V, "
        f"VDSQ = {point.vdsq:.4f} V, {_status_text(point.status)}"
    )
    return CaseResult(
        case_id=case.case_id,
        name=case.name,
        device=case.device.short_label,
        method=case.spec.method,
        given=_given(case.device, case.spec),
        expected=expected,
        observed=observed,
        passed=all(checks),
        point=point,
    )


def run_all() -> list[CaseResult]:
    return [run_case(case) for case in CASES]


# --------------------------------------------------------------------------
# Model-limit cases (ER-02 evidence): the answer must be refused, not fudged.
# --------------------------------------------------------------------------
@dataclass
class LimitResult:
    case_id: str
    name: str
    given: str
    expected: str
    observed: str
    passed: bool
    point: QPoint | None = field(default=None)


def run_limits() -> list[LimitResult]:
    results: list[LimitResult] = []

    # X1 - handout section 08 note: lower VDD until the region fails.
    point = solve_q(
        FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
        BiasSpec(method=SELF, vdd=6.0, rd=2e3, rs=1e3),
    )
    results.append(
        LimitResult(
            case_id="X1",
            name="EE02 with VDD = 6 V -> region fails",
            given="VDD = 6 V, RD = 2 kohm, RS = 1 kohm, IDSS = 8 mA, VP = -4 V",
            expected="OHMIC: VDSQ = 0 V < 2 V, model NOT applicable + W3",
            observed=f"{_status_text(point.status)}, VDSQ = {point.vdsq:.4f} V, warnings = {len(point.warnings)}",
            passed=point.status == OHMIC and any(w.startswith("W3") for w in point.warnings),
            point=point,
        )
    )

    # X2 - e-MOSFET below threshold is cutoff, not a square-law answer.
    point = solve_q(
        FETDevice(kind=EMOS, vt=2.0, k=1e-3),
        BiasSpec(method=FIXED, vdd=15.0, rd=2e3, rs=0.0, vgg=1.5),
    )
    results.append(
        LimitResult(
            case_id="X2",
            name="e-MOSFET with VG < VT -> cutoff",
            given="VT = 2 V, K = 1 mA/V^2, VG = 1.5 V",
            expected="CUTOFF, IDQ = 0 A (no square-law solution is claimed)",
            observed=f"{_status_text(point.status)}, IDQ = {point.idq * 1e3:.4f} mA",
            passed=point.status == CUTOFF and abs(point.idq) < 1e-15,
            point=point,
        )
    )

    # X3 - a JFET cannot take a positive gate bias.
    point = solve_q(
        FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
        BiasSpec(method=FIXED, vdd=15.0, rd=2e3, rs=0.0, vgg=2.0),
    )
    results.append(
        LimitResult(
            case_id="X3",
            name="JFET with VGG = +2 V -> input invalid",
            given="VGG = +2 V on a JFET (IDSS = 8 mA, VP = -4 V)",
            expected="INPUT INVALID + W7: the model stops at VGS = 0 V",
            observed=f"{_status_text(point.status)}, warnings = {len(point.warnings)}",
            passed=point.status == INVALID and any(w.startswith("W7") for w in point.warnings),
            point=point,
        )
    )

    # X4 - the rejected algebraic root must be reported, not used.
    point = solve_q(
        FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
        BiasSpec(method=DIVIDER, vdd=15.0, rd=1e3, rs=1e3, r1=400e3, r2=100e3),
    )
    rejected = [root for root in point.roots if not root.accepted]
    results.append(
        LimitResult(
            case_id="X4",
            name="EE03 keeps the physical root only",
            given="EE03 divider: VG = 3 V, RS = 1 kohm",
            expected="accepted root VGSQ = -1.127 V; the other root is rejected with a reason",
            observed=(
                f"accepted VGSQ = {point.vgsq:+.4f} V, "
                + (
                    f"rejected VGS = {rejected[0].vgs:+.4f} V ({rejected[0].reason})"
                    if rejected
                    else "no rejected root found"
                )
            ),
            passed=len(rejected) == 1 and rejected[0].vgs < point.device.vp,
            point=point,
        )
    )

    # X5 - no bias at all is a warning, not a silent ID = IDSS answer.
    point = solve_q(
        FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
        BiasSpec(method=FIXED, vdd=15.0, rd=2e3, rs=0.0, vgg=0.0),
    )
    results.append(
        LimitResult(
            case_id="X5",
            name="VGG = 0 V with RS = 0 ohm -> no bias",
            given="VGG = 0 V, RS = 0 ohm, IDSS = 8 mA",
            expected="IDQ = IDSS = 8 mA with warning W1",
            observed=f"IDQ = {point.idq * 1e3:.4f} mA, warnings = {len(point.warnings)}",
            passed=_close(point.idq * 1e3, 8.0, abs_tol=1e-6)
            and any(w.startswith("W1") for w in point.warnings),
            point=point,
        )
    )

    return results


def supported_matrix() -> list[tuple[str, str, bool]]:
    """The device x method grid, for the coverage table."""
    from .fetbias import SUPPORTED

    rows: list[tuple[str, str, bool]] = []
    for kind, label in ((JFET, "JFET"), (DMOS, "d-MOSFET"), (EMOS, "e-MOSFET")):
        for method in (FIXED, SELF, DIVIDER, FEEDBACK):
            rows.append((label, method, method in SUPPORTED[kind]))
    return rows


def validate_inputs() -> list[str]:
    """Sanity checks that must raise, used by the unit tests."""
    problems: list[str] = []
    for device, spec in (
        (FETDevice(kind=JFET, idss=8e-3, vp=2.0), BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=1e3)),
        (FETDevice(kind=EMOS, vt=2.0, k=0.0), BiasSpec(method=FIXED, vdd=15.0, rd=2e3, vgg=4.0)),
        (FETDevice(kind=JFET), BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=0.0)),
        (FETDevice(kind=EMOS), BiasSpec(method=DIVIDER, vdd=15.0, rd=2e3, rs=1e3, r1=0.0, r2=100e3)),
    ):
        try:
            solve_q(device, spec)
        except ModelError as exc:
            problems.append(str(exc))
    return problems
