"""DC bias solver shared by all nine Lab 06 cases (EE01-EE09).

Every bias network in the handout collapses to one straight line in the
``(VGS, ID)`` plane:

    VGS = A - B * ID

    +-----------+--------------------------------+------------------+
    | method    | A  (VGS at ID = 0)             | B  (V per amp)   |
    +-----------+--------------------------------+------------------+
    | fixed     | VGG (gate supply, signed)      | RS               |
    | self      | 0 V                            | RS               |
    | divider   | VDD * R2 / (R1 + R2)           | RS               |
    | feedback  | VDD (gate tied to drain)       | RD + RS          |
    +-----------+--------------------------------+------------------+

The operating point is where that line meets the device law, so the solver
only needs the device's ``id_at()``; the nine cases differ in how ``A`` and
``B`` are built, not in the mathematics.

The residual

    f(ID) = ID_device(A - B*ID) - ID

is strictly decreasing on ``[0, ID_device(A)]`` for every supported device
and every ``B >= 0``, so a bisection on that bracket has exactly one root and
needs no initial guess.  The algebraic quadratic is still solved separately so
the rejected root can be reported and explained (the handout asks for the
physical root to be justified, not just found).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .fet_device import DMOS, DMOS_GATE_WARN_V, EMOS, FETDevice, ID_TOL, ModelError

FIXED = "fixed"
SELF = "self"
DIVIDER = "divider"
FEEDBACK = "feedback"

METHODS = (FIXED, SELF, DIVIDER, FEEDBACK)

METHOD_LABELS = {
    FIXED: "Fixed bias",
    SELF: "Self-bias",
    DIVIDER: "Voltage-divider bias",
    FEEDBACK: "Drain-to-gate feedback",
}

#: Which bias methods are required for which device (handout section 02).
SUPPORTED = {
    "jfet": (FIXED, SELF, DIVIDER),
    "dmos": (FIXED, SELF, DIVIDER),
    "emos": (FIXED, DIVIDER, FEEDBACK),
}

SATURATION = "saturation"
OHMIC = "ohmic"
CUTOFF = "cutoff"
INVALID = "invalid"
NO_ROOT = "no_root"

STATUS_LABELS = {
    SATURATION: "SATURATION - model valid",
    OHMIC: "OHMIC - region not covered",
    CUTOFF: "CUTOFF - device off",
    INVALID: "INPUT INVALID",
    NO_ROOT: "NO PHYSICAL ROOT",
}

STATUS_SHORT = {
    SATURATION: "MODEL_VALID",
    OHMIC: "REGION_FAIL",
    CUTOFF: "CUTOFF",
    INVALID: "INPUT_INVALID",
    NO_ROOT: "NO_ROOT",
}

NEAR_EDGE_V = 0.5
NEAR_CUTOFF_V = 0.1


@dataclass(frozen=True)
class BiasSpec:
    """One bias network, in SI units."""

    method: str
    vdd: float
    rd: float
    rs: float = 0.0
    rg: float = 1e6
    r1: float = 0.0
    r2: float = 0.0
    vgg: float = 0.0  # signed gate supply voltage, used by the fixed method

    def __post_init__(self) -> None:
        if self.method not in METHODS:
            raise ModelError(
                f"unknown bias method '{self.method}' (use one of: {', '.join(METHODS)})"
            )
        if self.vdd <= 0.0:
            raise ModelError(f"VDD must be > 0 V (got {self.vdd:g} V)")
        if self.rd < 0.0:
            raise ModelError(f"RD must be >= 0 ohm (got {self.rd:g} ohm)")
        if self.rs < 0.0:
            raise ModelError(f"RS must be >= 0 ohm (got {self.rs:g} ohm)")
        if self.rg < 0.0:
            raise ModelError(f"RG must be >= 0 ohm (got {self.rg:g} ohm)")
        if self.method == DIVIDER:
            if self.r1 <= 0.0 or self.r2 <= 0.0:
                raise ModelError(
                    "voltage-divider bias needs R1 > 0 ohm and R2 > 0 ohm "
                    f"(got R1 = {self.r1:g} ohm, R2 = {self.r2:g} ohm)"
                )
        if self.method == FEEDBACK and self.rd <= 0.0:
            raise ModelError("drain-to-gate feedback needs RD > 0 ohm (the gate is tied to VD)")
        if self.method == SELF and self.rs <= 0.0:
            raise ModelError(
                "self-bias needs RS > 0 ohm: with RS = 0 there is no VGS = -ID*RS feedback"
            )

    # --------------------------------------------------------- the bias line
    @property
    def a(self) -> float:
        """VGS at ID = 0 (the gate-source voltage the network applies with no current)."""
        if self.method == FIXED:
            return self.vgg
        if self.method == SELF:
            return 0.0
        if self.method == DIVIDER:
            return self.vdd * self.r2 / (self.r1 + self.r2)
        return self.vdd  # feedback: gate sits at the drain node

    @property
    def b(self) -> float:
        """ID coefficient of the bias line, in volts per ampere."""
        if self.method == FEEDBACK:
            return self.rd + self.rs
        return self.rs

    def gate_node(self, vd: float) -> float:
        """Gate node voltage VG for the solved drain voltage."""
        if self.method == FIXED:
            return self.vgg
        if self.method == SELF:
            return 0.0
        if self.method == DIVIDER:
            return self.vdd * self.r2 / (self.r1 + self.r2)
        return vd  # feedback: IG = 0, so RG drops no voltage

    def bias_equation(self) -> str:
        if self.method == FIXED:
            return "VGS = VGG - ID*RS" if self.rs > 0 else "VGS = VGG  (source grounded)"
        if self.method == SELF:
            return "VGS = -ID*RS  (VG = 0 V)"
        if self.method == DIVIDER:
            return "VGS = VDD*R2/(R1+R2) - ID*RS"
        return "VGS = VD = VDD - ID*(RD+RS)  (IG = 0)"

    def line_label(self) -> str:
        if self.method == FIXED:
            return "Fixed bias (VGS = VGG)"
        if self.method == SELF:
            return "Self-bias line (VGS = -ID*RS)"
        if self.method == DIVIDER:
            return "Divider bias line (VGS = VG - ID*RS)"
        return "Feedback line (VGS = VD = VDD - ID*RD)"


@dataclass
class Root:
    """One algebraic intersection of the device law and the bias line."""

    vgs: float
    id: float
    accepted: bool
    reason: str


@dataclass
class QPoint:
    """Solved DC operating point with everything needed to explain it."""

    device: FETDevice
    spec: BiasSpec
    status: str
    idq: float
    vgsq: float
    vdsq: float
    vg: float
    vs: float
    vd: float
    vds_sat_min: float
    a: float
    b: float
    residual_device: float
    residual_bias: float
    iterations: int
    bracket_width: float
    warnings: list[str] = field(default_factory=list)
    roots: list[Root] = field(default_factory=list)
    note: str = ""

    # ------------------------------------------------------------- verdicts
    @property
    def model_applicable(self) -> bool:
        """ER-02: only a saturation Q-point may be called a valid operating point."""
        return self.status == SATURATION

    @property
    def status_short(self) -> str:
        return STATUS_SHORT[self.status]

    @property
    def status_label(self) -> str:
        return STATUS_LABELS[self.status]

    @property
    def bias_line_points(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """Two ``(VGS, ID)`` end points of the bias line for plotting."""
        id_hi = max(self.device.id_max(), self.idq, 1e-9)
        if self.b == 0.0:
            return ((self.a, 0.0), (self.a, id_hi))
        return ((self.a, 0.0), (self.a - self.b * id_hi, id_hi))

    # ------------------------------------------------------------ equations
    def steps(self) -> list[str]:
        """The substitution chain, so the user can check every number by hand."""
        device = self.device
        spec = self.spec
        lines: list[str] = []

        lines.append(f"Device law   : {device.equation()}")
        if device.is_shockley:
            lines.append(f"               IDSS = {device.idss * 1e3:.6g} mA, VP = {device.vp:.6g} V")
        else:
            lines.append(
                f"               K = {device.k * 1e3:.6g} mA/V^2, VT = {device.vt:.6g} V"
            )
        lines.append(f"Bias relation: {spec.bias_equation()}")

        if spec.method == DIVIDER:
            lines.append(
                f"               VG = VDD*R2/(R1+R2) = {spec.vdd:.6g}*{spec.r2:.6g}"
                f"/({spec.r1:.6g}+{spec.r2:.6g}) = {self.a:.6g} V"
            )
        if spec.method == FEEDBACK:
            lines.append(
                f"               gate tied to drain through RG, IG = 0 -> VG = VD = {self.vd:.6g} V"
            )

        lines.append(
            f"Line form    : VGS = A - B*ID with A = {self.a:.6g} V, B = {self.b:.6g} V/A"
        )
        lines.append("")

        if self.status == INVALID:
            low, high = device.gate_window()
            lines.append(
                f"Invalid input: the bias network asks for VGS = {self.vgsq:+.6g} V, but the "
                f"{device.short_label} model is only valid for {low:g} V < VGS <= {high:g} V."
            )
            lines.append(
                "               No drain current and no Q-point are computed; see the warning below."
            )
            return lines

        if self.status == CUTOFF:
            lines.append(
                f"Cutoff check : at ID = 0, VGS = A = {self.a:.6g} V and "
                f"{device.cutoff_note()} -> the channel is off, IDQ = 0 A"
            )
            lines.append(
                f"Node voltages: VS = IDQ*RS = {self.vs:.6g} V, "
                f"VD = VDD - IDQ*RD = {self.vd:.6g} V, VG = {self.vg:.6g} V"
            )
            return lines

        if self.b == 0.0:
            lines.append(f"VGS fixed    : VGSQ = VGG = {self.vgsq:.6g} V (no current-dependent term)")
            if device.is_shockley:
                lines.append(
                    f"ID from law  : IDQ = {device.idss * 1e3:.6g} mA * "
                    f"(1 - ({self.vgsq:.6g})/({device.vp:.6g}))^2 = {self.idq * 1e3:.6g} mA"
                )
            else:
                lines.append(
                    f"ID from law  : IDQ = {device.k * 1e3:.6g} mA/V^2 * "
                    f"({self.vgsq:.6g} - {device.vt:.6g})^2 = {self.idq * 1e3:.6g} mA"
                )
        else:
            lines.append(
                f"Intersection : solve {device.equation()} together with VGS = A - B*ID "
                f"-> IDQ = {self.idq * 1e3:.6g} mA, VGSQ = {self.vgsq:.6g} V"
            )
            lines.append(
                f"Check        : VGSQ = A - B*IDQ = {self.a:.6g} - {self.b:.6g}*"
                f"{self.idq:.6g} = {self.a - self.b * self.idq:.6g} V"
            )

        lines.append(
            f"Node voltages: VS = IDQ*RS = {self.vs:.6g} V, "
            f"VD = VDD - IDQ*RD = {self.vd:.6g} V, VG = {self.vg:.6g} V"
        )
        lines.append(
            f"               VGSQ = VG - VS = {self.vg - self.vs:.6g} V, "
            f"VDSQ = VD - VS = {self.vdsq:.6g} V"
        )
        lines.append(
            f"Region check : VDSQ {'>=' if self.vdsq >= self.vds_sat_min else '<'} "
            f"VGSQ - {device.threshold_name} = {self.vds_sat_min:.6g} V "
            f"-> {STATUS_LABELS[self.status]}"
        )
        return lines


# --------------------------------------------------------------------- solve
def _bisect(f, low: float, high: float, tolerance: float) -> tuple[float, int, float]:
    """Bisection for a strictly **increasing** function with f(low) < 0 < f(high)."""
    iterations = 0
    width = high - low
    for iterations in range(1, 401):
        mid = 0.5 * (low + high)
        if f(mid) > 0.0:
            high = mid
        else:
            low = mid
        width = high - low
        if width <= tolerance:
            break
    return 0.5 * (low + high), iterations, width


def _quadratic(a2: float, a1: float, a0: float) -> list[float]:
    if abs(a2) < 1e-30:
        if abs(a1) < 1e-30:
            return []
        return [-a0 / a1]
    disc = a1 * a1 - 4.0 * a2 * a0
    if disc < 0.0:
        return []
    root = math.sqrt(disc)
    return [(-a1 - root) / (2.0 * a2), (-a1 + root) / (2.0 * a2)]


def analytic_roots(device: FETDevice, spec: BiasSpec) -> list[Root]:
    """Both algebraic intersections of the bias line and the device law.

    The solver itself uses bisection; this exists so the rejected root can be
    named and explained (a common exam mistake is quoting the wrong root).
    """
    a, b = spec.a, spec.b
    if b == 0.0:
        return []

    if device.is_shockley:
        # VP^2 (A - c) = B*IDSS*(VP - c)^2, with c = VGS
        vp = device.vp
        coeffs = (
            b * device.idss,
            vp * vp - 2.0 * b * device.idss * vp,
            b * device.idss * vp * vp - vp * vp * a,
        )
    else:
        # A - c = B*K*(c - VT)^2, with c = VGS
        k, vt = device.k, device.vt
        coeffs = (b * k, 1.0 - 2.0 * b * k * vt, b * k * vt * vt - a)

    roots: list[Root] = []
    for c in sorted(_quadratic(*coeffs)):
        current = (a - c) / b
        low, high = device.gate_window()
        if current < 0.0:
            roots.append(Root(c, current, False, "gives a negative drain current"))
        elif not (low < c <= high):
            roots.append(
                Root(
                    c,
                    current,
                    False,
                    f"VGS = {c:.4g} V is outside the model window "
                    f"({low:g} V < VGS <= {high:g} V)",
                )
            )
        else:
            roots.append(Root(c, current, True, "inside the model window"))
    return roots


def _invalid_point(device: FETDevice, spec: BiasSpec, a: float, b: float, reason: str) -> QPoint:
    """A Q-point object that refuses to claim an answer (ER-02)."""
    return QPoint(
        device=device,
        spec=spec,
        status=INVALID,
        idq=0.0,
        vgsq=a,
        vdsq=spec.vdd,
        vg=spec.gate_node(spec.vdd),
        vs=0.0,
        vd=spec.vdd,
        vds_sat_min=a - device.threshold,
        a=a,
        b=b,
        residual_device=0.0,
        residual_bias=0.0,
        iterations=0,
        bracket_width=0.0,
        warnings=[reason],
        roots=analytic_roots(device, spec),
        note="Input invalid: the device model does not cover the gate bias this network asks for.",
    )


def solve_q(device: FETDevice, spec: BiasSpec) -> QPoint:
    """Find the DC operating point of ``device`` in the ``spec`` network.

    The bias line ``VGS = A - B*ID`` is monotone, so the solver bisects on VGS
    instead of ID:  ``g(VGS) = VGS + B*ID(VGS) - A`` is strictly increasing and
    has at most one root inside the device's valid gate window.  That removes
    the classic "which quadratic root do I keep" mistake from the code itself.
    """
    a, b = spec.a, spec.b
    warnings: list[str] = []
    note = ""
    roots = analytic_roots(device, spec)
    lo, hi = device.gate_window()

    # --------------------------------------------------------- solve for VGS
    iterations = 0
    width = 0.0

    if b == 0.0:
        if device.kind == "jfet" and a > 1e-12:
            return _invalid_point(
                device,
                spec,
                a,
                b,
                f"W7  VGS would be {a:.4g} V > 0 V: a JFET gate junction would be forward "
                "biased, so the Shockley model does not cover this bias. Use a negative gate "
                "supply, or use the d-MOSFET / e-MOSFET when the gate bias is positive.",
            )
        vgsq = a
        idq = device.id_at(a)
    elif a <= lo:
        # At ID = 0 the gate is already below the threshold -> the device is off.
        vgsq = a
        idq = 0.0
    else:
        # Highest VGS the bias line can reach: for a JFET the model stops at 0 V,
        # for the other two families the line may legitimately ask for VGS > 0.
        vgs_hi = min(a, 0.0) if device.kind == "jfet" else max(a, 0.0)
        g_hi = vgs_hi + b * device.id_at(vgs_hi) - a
        if g_hi < 0.0:
            return _invalid_point(
                device,
                spec,
                a,
                b,
                f"W7  the bias line needs VGS > {vgs_hi:.4g} V to carry the current, but the "
                f"{device.short_label} model stops at VGS = {vgs_hi:.4g} V (forward-biased "
                "gate junction). This bias network cannot be verified with this model.",
            )
        tolerance = 1e-15 * max(1.0, abs(a))
        vgsq, iterations, width = _bisect(
            lambda vgs: vgs + b * device.id_at(vgs) - a, lo, vgs_hi, tolerance
        )
        idq = (a - vgsq) / b

    # ------------------------------------------------------ node voltages
    vs = idq * spec.rs
    vd = spec.vdd - idq * spec.rd
    vg = spec.gate_node(vd)
    vgsq = vg - vs
    vdsq = vd - vs
    vds_sat_min = vgsq - device.threshold

    if abs(vs) < 1e-12:
        vs = 0.0
    if abs(vdsq) < 1e-9:
        vdsq = 0.0

    # -------------------------------------------------------------- status
    cutoff = idq <= ID_TOL or vgsq <= device.threshold
    if cutoff:
        status = CUTOFF
    elif vdsq < -1e-9:
        status = NO_ROOT
    elif vdsq + 1e-9 >= vds_sat_min:
        status = SATURATION
    else:
        status = OHMIC

    residual_device = idq - device.id_at(vgsq)
    residual_bias = vgsq - (a - b * idq)

    # ------------------------------------------------------------ warnings
    if b == 0.0 and abs(a) < 1e-12:
        warnings.append(
            "W1  VGG = 0 V and RS = 0 ohm: there is no bias at all, so VGS = 0 V and "
            "ID = IDSS. This is not a usable bias design."
        )
    elif spec.method == FIXED and spec.rs == 0.0:
        warnings.append(
            "W2  RS = 0 ohm: fixed gate bias only. There is no source feedback, so ID "
            "follows IDSS/VP directly and any device spread appears in the Q-point."
        )

    if status == OHMIC:
        warnings.append(
            f"W3  VDSQ = {vdsq:.4g} V < VGSQ - {device.threshold_name} = {vds_sat_min:.4g} V: "
            "the device is in the ohmic/triode region, so this square-law model is NOT "
            "applicable and IDQ must not be reported as a valid Q-point."
        )
    elif status == SATURATION and vdsq < vds_sat_min + NEAR_EDGE_V:
        warnings.append(
            f"W4  VDSQ = {vdsq:.4g} V is within {NEAR_EDGE_V:g} V of the saturation edge "
            f"({vds_sat_min:.4g} V): a small change of VDD/RD/RS will push the Q-point "
            "into the ohmic region."
        )

    if status != CUTOFF and vdsq <= 1e-9 and status != OHMIC:
        warnings.append(
            f"W5  VDSQ = {vdsq:.4g} V <= 0 V: the drain is not above the source, so this "
            "operating point is not physical for the assumed network."
        )

    if status != CUTOFF and (vgsq - device.threshold) < NEAR_CUTOFF_V:
        warnings.append(
            f"W6  VGSQ = {vgsq:.4g} V is within {NEAR_CUTOFF_V:g} V of "
            f"{device.threshold_name} = {device.threshold:.4g} V: the device is almost off "
            "and IDQ is very sensitive to device spread."
        )

    if device.kind == DMOS and vgsq > DMOS_GATE_WARN_V:
        warnings.append(
            f"W8  VGSQ = {vgsq:.4g} V > {DMOS_GATE_WARN_V:g} V: a real depletion MOSFET "
            "forward-biases its gate junction here (IG is no longer 0), so the ideal "
            "IG = 0 assumption is optimistic. The square law still shows the trend."
        )

    if device.kind == EMOS and spec.method == SELF:
        warnings.append(
            "W9  e-MOSFET self-bias is not a standard circuit: grounding the gate with a "
            "source resistor cannot lift VGS above VT. Use fixed, divider or feedback bias."
        )

    if status == NO_ROOT:
        warnings.append(
            f"W10 VDSQ = {vdsq:.4g} V < 0 V: the bias line only meets the device law at a "
            "point the network cannot physically reach. Change VDD/RD/RS or the gate bias."
        )

    if status == CUTOFF:
        note = (
            f"Cutoff: {device.cutoff_note()} at the applied gate bias, so IDQ = 0 A and "
            "there is no conducting Q-point to verify."
        )
    elif status == OHMIC:
        note = (
            "Region not covered: the intersection exists mathematically but VDS is below "
            "the saturation boundary, so the square-law model cannot confirm this Q-point."
        )
    elif status == NO_ROOT:
        note = "No physical root: the assumed network cannot hold the device in saturation."

    return QPoint(
        device=device,
        spec=spec,
        status=status,
        idq=idq,
        vgsq=vgsq,
        vdsq=vdsq,
        vg=vg,
        vs=vs,
        vd=vd,
        vds_sat_min=vds_sat_min,
        a=a,
        b=b,
        residual_device=residual_device,
        residual_bias=residual_bias,
        iterations=iterations,
        bracket_width=width,
        warnings=warnings,
        roots=roots,
        note=note,
    )


# --------------------------------------------------------------------- sweep
SWEEP_PARAMETERS = {
    "vdd": "VDD",
    "rd": "RD",
    "rs": "RS",
    "vgg": "VGG",
    "vt": "VT",
    "k": "K",
    "idss": "IDSS",
    "vp": "VP",
}


def sweep(device: FETDevice, spec: BiasSpec, parameter: str, values: list[float]) -> list[tuple[float, QPoint]]:
    """Re-solve the same network for several values of one parameter."""
    if parameter not in SWEEP_PARAMETERS:
        raise ModelError(f"cannot sweep '{parameter}' (use one of: {', '.join(SWEEP_PARAMETERS)})")
    rows: list[tuple[float, QPoint]] = []
    for value in values:
        if parameter in ("vdd", "rd", "rs", "vgg"):
            new_spec = BiasSpec(
                method=spec.method,
                vdd=value if parameter == "vdd" else spec.vdd,
                rd=value if parameter == "rd" else spec.rd,
                rs=value if parameter == "rs" else spec.rs,
                rg=spec.rg,
                r1=spec.r1,
                r2=spec.r2,
                vgg=value if parameter == "vgg" else spec.vgg,
            )
            rows.append((value, solve_q(device, new_spec)))
        else:
            kwargs = {
                "kind": device.kind,
                "idss": value if parameter == "idss" else device.idss,
                "vp": value if parameter == "vp" else device.vp,
                "vt": value if parameter == "vt" else device.vt,
                "k": value if parameter == "k" else device.k,
            }
            rows.append((value, solve_q(FETDevice(**kwargs), spec)))
    return rows


def default_spec(method: str) -> BiasSpec:
    """Textbook defaults for a method, used when the UI switches circuit."""
    if method == FEEDBACK:
        return BiasSpec(method=FEEDBACK, vdd=12.0, rd=2e3, rs=0.0, rg=1e6)
    if method == DIVIDER:
        return BiasSpec(method=DIVIDER, vdd=15.0, rd=2e3, rs=1e3, rg=1e6, r1=400e3, r2=100e3)
    if method == SELF:
        return BiasSpec(method=SELF, vdd=15.0, rd=2e3, rs=1e3, rg=1e6)
    return BiasSpec(method=FIXED, vdd=15.0, rd=2e3, rs=0.0, rg=1e6, vgg=-2.0)
