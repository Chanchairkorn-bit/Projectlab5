"""Text report for the Lab 06 analyzer (CLI output + saved report.txt)."""

from __future__ import annotations

from pathlib import Path

from .fetbias import METHOD_LABELS, QPoint

MODEL_LIMITS = [
    "JFET / d-MOSFET: ID = IDSS*(1 - VGS/VP)^2, VP < 0; JFET needs VP <= VGS <= 0 V.",
    "d-MOSFET may be biased with VGS = 0 V or VGS > 0 V (ID can exceed IDSS).",
    "e-MOSFET: ID = K*(VGS - VT)^2 for VGS > VT; VGS <= VT is cutoff, ID = 0 A.",
    "Saturation check: VDS >= VGS - VP (JFET/d-MOS) or VDS >= VGS - VT (e-MOS).",
    "If VDS is below that limit the device is ohmic and the square law is not valid.",
    "No channel-length modulation, no gate leakage, no breakdown, no temperature drift.",
    "RG carries no DC current (IG = 0), so it never changes the Q-point in this model.",
]


def build_report(point: QPoint, files: list[Path] | None = None) -> str:
    device, spec = point.device, point.spec
    lines: list[str] = []
    lines.append("=" * 80)
    lines.append(" Projectlab5 - Lab 06 | FET Bias & Q-Point Analyzer")
    lines.append(" JFET / d-MOSFET / e-MOSFET  -  N-channel DC operating point")
    lines.append("=" * 80)
    lines.append("")

    lines.append("[1] DEVICE & CIRCUIT")
    lines.append(f"  FET family   : {device.label}")
    lines.append(f"  Bias method  : {METHOD_LABELS[spec.method]}")
    if device.is_shockley:
        lines.append(f"  IDSS         = {device.idss * 1e3:g} mA = {device.idss:g} A")
        lines.append(f"  VP           = {device.vp:g} V   (VGS(off), negative for N-channel)")
    else:
        lines.append(f"  VT           = {device.vt:g} V   (threshold)")
        lines.append(f"  K            = {device.k * 1e3:g} mA/V^2 = {device.k:g} A/V^2")
    lines.append(f"  VDD          = {spec.vdd:g} V")
    lines.append(f"  RD           = {spec.rd:g} ohm   ({spec.rd / 1e3:g} kohm)")
    lines.append(f"  RS           = {spec.rs:g} ohm   ({spec.rs / 1e3:g} kohm)")
    if spec.method == "divider":
        lines.append(f"  R1           = {spec.r1:g} ohm   ({spec.r1 / 1e3:g} kohm)")
        lines.append(f"  R2           = {spec.r2:g} ohm   ({spec.r2 / 1e3:g} kohm)")
    if spec.method == "fixed":
        lines.append(f"  VGG          = {spec.vgg:g} V   (signed gate supply)")
    if spec.method in ("self", "feedback"):
        lines.append(f"  RG           = {spec.rg:g} ohm   (IG = 0 -> no DC effect)")
    lines.append(f"  Bias line    : VGS = A - B*ID  with A = {point.a:g} V, B = {point.b:g} V/A")
    lines.append(f"  Bias eq.     : {spec.bias_equation()}")
    lines.append("")

    lines.append("[2] Q-POINT AND OPERATING STATUS")
    lines.append(f"  IDQ          = {point.idq * 1e3:.4f} mA  ({point.idq:.6g} A)")
    lines.append(f"  VGSQ         = {point.vgsq:+.4f} V")
    lines.append(f"  VDSQ         = {point.vdsq:.4f} V")
    lines.append(f"  VG           = {point.vg:+.4f} V")
    lines.append(f"  VS           = {point.vs:.4f} V")
    lines.append(f"  VD           = {point.vd:.4f} V")
    lines.append(
        f"  VDS(sat,min) = VGSQ - {device.threshold_name} = {point.vds_sat_min:.4f} V"
    )
    lines.append(f"  Status       : {point.status_label}  [{point.status_short}]")
    if point.status == "saturation":
        lines.append(
            f"  Region check : VDSQ = {point.vdsq:.4f} V >= {point.vds_sat_min:.4f} V -> PASS"
        )
    elif point.status == "ohmic":
        lines.append(
            f"  Region check : VDSQ = {point.vdsq:.4f} V < {point.vds_sat_min:.4f} V -> FAIL "
            "(model not applicable, IDQ is NOT a confirmed Q-point)"
        )
    elif point.status == "cutoff":
        lines.append(f"  Region check : {device.cutoff_note()} -> CUTOFF (IDQ = 0 A)")
    else:
        lines.append(f"  Region check : {point.note}")
    lines.append(
        f"  Residuals    : device = {point.residual_device:.2e} A, "
        f"bias = {point.residual_bias:.2e} V"
    )
    lines.append("")

    lines.append("[3] EQUATIONS AND SUBSTITUTION")
    for row in point.steps():
        lines.append(f"  {row}")
    lines.append("")

    if point.roots:
        lines.append("[4] ALGEBRAIC ROOTS (physical root selection)")
        for root in point.roots:
            flag = "ACCEPTED" if root.accepted else "rejected"
            lines.append(
                f"  VGS = {root.vgs:+.4f} V, ID = {root.id * 1e3:.4f} mA  -> {flag}: {root.reason}"
            )
        lines.append("")

    lines.append("[5] WARNINGS")
    if point.warnings:
        for warning in point.warnings:
            lines.append(f"  ! {warning}")
    else:
        lines.append("  none")
    lines.append("")

    lines.append("[6] MODEL LIMITS")
    for item in MODEL_LIMITS:
        lines.append(f"  - {item}")
    lines.append("")

    if files:
        lines.append("[7] OUTPUT FILES")
        for path in files:
            lines.append(f"  {path}")
        lines.append("")

    return "\n".join(lines)
