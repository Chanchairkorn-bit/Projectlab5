"""DC bias solver for the generalised gate-bias circuit.

Circuit (N-channel JFET, gate resistor RG, source resistor RS, optional
gate battery VGG):

    VG   = -VGG                (battery negative terminal at the gate)
    VS   =  ID * RS
    VGS  = -VGG - ID * RS
    VD   =  VDD - ID * RD
    VDS  =  VDD - ID * (RD + RS)

Two special cases of the same equation:

* VGG = 0 V            -> classic self-bias (the Lab 05 case)
* RS  = 0 ohm, VGG > 0 -> fixed gate bias (battery sets VGS)

The Shockley law is substituted into the bias equation, giving

    f(ID) = IDSS * (1 - VGS(ID)/VP)^2 - ID

which is strictly decreasing on [0, IDSS] for VGG >= 0, RS >= 0, VP < 0,
so a bisection over that bracket has exactly one root and needs no
root-selection guesswork.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .jfet_model import JFET, ModelError

NEAR_EDGE_V = 0.5  # warn when VDS is within this distance of VDS(sat,min)
NEAR_CUTOFF_V = 0.1  # warn when VGS is within this distance of VP
ID_TOL = 1e-15  # A, treated as "no current"

SATURATION = "saturation"
OHMIC = "ohmic"
CUTOFF = "cutoff"

REGION_LABELS = {
    SATURATION: "SATURATION",
    OHMIC: "OHMIC / TRIODE",
    CUTOFF: "CUTOFF",
}


@dataclass
class BiasResult:
    """Solved DC operating point plus verification data."""

    idq: float
    vgsq: float
    vdsq: float
    vd: float
    vs: float
    vds_sat_min: float
    region: str
    residual_shockley: float
    residual_bias: float
    iterations: int
    bracket_width: float
    warnings: list[str] = field(default_factory=list)

    @property
    def model_applicable(self) -> bool:
        return self.region == SATURATION


def _check_inputs(vdd: float, rd: float, rs: float, vgg: float) -> None:
    if vdd <= 0.0:
        raise ModelError(f"VDD must be > 0 V (got {vdd:g} V)")
    if rd < 0.0:
        raise ModelError(f"RD must be >= 0 ohm (got {rd:g} ohm)")
    if rs < 0.0:
        raise ModelError(f"RS must be >= 0 ohm (got {rs:g} ohm)")
    if vgg < 0.0:
        raise ModelError(f"VGG must be >= 0 V (got {vgg:g} V)")


def solve(jfet: JFET, vdd: float, rd: float, rs: float, vgg: float = 0.0) -> BiasResult:
    """Solve the DC operating point and classify the region of operation."""
    _check_inputs(vdd, rd, rs, vgg)

    vgs_no_current = -vgg  # VGS when ID = 0 (VS = 0)
    if vgs_no_current <= jfet.vp:
        idq = 0.0
        iterations = 0
        bracket_width = 0.0
    else:
        def f(current: float) -> float:
            return jfet.id_at(-vgg - current * rs) - current

        low, high = 0.0, jfet.idss
        tolerance = 1e-15 * max(1.0, jfet.idss)
        iterations = 0
        bracket_width = high - low
        for iterations in range(1, 301):
            mid = 0.5 * (low + high)
            if f(mid) > 0.0:
                low = mid
            else:
                high = mid
            bracket_width = high - low
            if bracket_width <= tolerance:
                break
        idq = 0.5 * (low + high)

    vgsq = -vgg - idq * rs
    vs = idq * rs
    vd = vdd - idq * rd
    vdsq = vdd - idq * (rd + rs)
    vds_sat_min = vgsq - jfet.vp

    # Snap numerically-zero voltages (bisection round-off) to exactly 0 V so a
    # cancelled VDS is reported as 0 V instead of 1.4e-12 V.
    if abs(vdsq) < 1e-9:
        vdsq = 0.0
    if abs(vs) < 1e-12:
        vs = 0.0

    if idq <= ID_TOL or vgsq <= jfet.vp:
        region = CUTOFF
    elif vdsq >= vds_sat_min:
        region = SATURATION
    else:
        region = OHMIC

    residual_shockley = idq - jfet.id_at(vgsq)
    residual_bias = vgsq + vgg + idq * rs

    warnings: list[str] = []
    if rs == 0.0 and vgg == 0.0:
        warnings.append(
            "W1  RS = 0 ohm and VGG = 0 V: no bias at all, VGS = 0 V and ID = IDSS. "
            "This is not a self-bias design."
        )
    elif rs == 0.0:
        warnings.append(
            "W2  RS = 0 ohm: fixed gate bias (the battery sets VGS). "
            "There is no self-bias feedback, so ID tracks IDSS and VP directly."
        )

    if region == OHMIC:
        warnings.append(
            f"W3  VDS = {vdsq:.4g} V < VDS(sat,min) = {vds_sat_min:.4g} V: the device is in the "
            "ohmic/triode region, so the Shockley saturation model is NOT applicable and the "
            "reported IDQ must not be treated as a valid Q-point."
        )
    elif region == SATURATION and vdsq < vds_sat_min + NEAR_EDGE_V:
        warnings.append(
            f"W4  VDS = {vdsq:.4g} V is within {NEAR_EDGE_V:g} V of VDS(sat,min) = "
            f"{vds_sat_min:.4g} V: the Q-point is close to the edge of saturation and will move "
            "into the ohmic region for small parameter or supply changes."
        )

    if region != CUTOFF and vdsq <= -1e-9:
        warnings.append(
            f"W5  VDS = {vdsq:.4g} V <= 0 V: VD is not above VS, so this operating point is not "
            "physical for the assumed bias network. Check VDD, RD and RS."
        )

    if region != CUTOFF and (vgsq - jfet.vp) < NEAR_CUTOFF_V:
        warnings.append(
            f"W6  VGS = {vgsq:.4g} V is within {NEAR_CUTOFF_V:g} V of VP = {jfet.vp:.4g} V: the "
            "device is almost cut off and ID is very sensitive to IDSS/VP spread."
        )

    return BiasResult(
        idq=idq,
        vgsq=vgsq,
        vdsq=vdsq,
        vd=vd,
        vs=vs,
        vds_sat_min=vds_sat_min,
        region=region,
        residual_shockley=residual_shockley,
        residual_bias=residual_bias,
        iterations=iterations,
        bracket_width=bracket_width,
        warnings=warnings,
    )
