"""Text report and CSV export for the JFET analyzer.

Every quantity is printed with an explicit unit, and the same numbers are
also shown in SI so a reader can never confuse mA with A or kohm with ohm.
"""

from __future__ import annotations

import csv
from pathlib import Path

from .bias import REGION_LABELS, BiasResult, SATURATION
from .jfet_model import JFET
from .units import (
    CURRENT_LABELS,
    CURRENT_UNITS,
    RESISTANCE_LABELS,
    RESISTANCE_UNITS,
    VOLTAGE_LABELS,
    VOLTAGE_UNITS,
    fmt,
    fmt_sci,
)

MODEL_LIMITATIONS = [
    "Valid only for VP <= VGS <= 0 V and VDS >= VGS - VP (saturation region).",
    "VGS <= VP -> cutoff (ID = 0). VGS > 0 V (forward gate bias) -> out of scope.",
    "If VDS < VGS - VP the device is in the ohmic/triode region and ID also depends on VDS.",
    "No channel-length modulation (lambda), no gate leakage (IGSS), no breakdown",
    "  (V(BR)GSS), no junction capacitances (Ciss, Crss): not for high-frequency use.",
    "IDSS and VP vary widely between devices of the same part number; one value is an estimate.",
    "Temperature drift is ignored: IDSS falls and |VP| shifts as temperature rises.",
    "RG carries no DC gate current, so RG does not change the Q-point (it only sets VG).",
    "Self-bias can only produce VGS <= 0 V; a stable Q-point may need another bias topology.",
]


def _input_line(name: str, entered: str, si_value: float, si_unit: str) -> str:
    return f"  {name:<5}= {entered:<12}= {si_value:.5g} {si_unit}"


def build_report(
    *,
    jfet: JFET,
    inputs: dict[str, float],
    entered: dict[str, str],
    result: BiasResult | None = None,
    transfer_vgs: float | None = None,
    files: list[Path] | None = None,
    unit_current: str = "ma",
    unit_voltage: str = "v",
    unit_resistance: str = "kohm",
    points: int = 201,
) -> str:
    uc, uv, ur = unit_current, unit_voltage, unit_resistance

    def cur(value: float) -> str:
        return fmt(value, uc, CURRENT_UNITS, CURRENT_LABELS)

    def vol(value: float) -> str:
        return fmt(value, uv, VOLTAGE_UNITS, VOLTAGE_LABELS)

    lines: list[str] = []
    lines.append("=" * 76)
    lines.append(" Projectlab5 - JFET Analyzer  |  ENG29 2121 Lab 05")
    lines.append(" N-channel JFET DC analysis: Shockley transfer + gate-bias Q-point")
    lines.append("=" * 76)
    lines.append("")

    # ---------------------------------------------------------------- inputs
    lines.append("[1] INPUTS")
    lines.append(_input_line("IDSS", entered["idss"], jfet.idss, "A"))
    lines.append(_input_line("VP", entered["vp"], jfet.vp, "V"))
    if result is not None:
        lines.append(_input_line("VDD", entered["vdd"], inputs["vdd"], "V"))
        lines.append(_input_line("RD", entered["rd"], inputs["rd"], "ohm"))
        lines.append(_input_line("RS", entered["rs"], inputs["rs"], "ohm"))
        lines.append(_input_line("RG", entered["rg"], inputs["rg"], "ohm"))
        lines.append(_input_line("VGG", entered["vgg"], inputs["vgg"], "V"))
        lines.append("  Note: IG ~ 0 A, so RG drops no voltage and does not move the Q-point.")
        if inputs["vgg"] == 0.0:
            lines.append("  VGG = 0 V -> pure self-bias (VG = 0 V, VGS = -ID*RS).")
        elif inputs["rs"] == 0.0:
            lines.append("  RS = 0 ohm -> fixed gate bias (the battery sets VGS = -VGG).")
        else:
            lines.append("  VGG > 0 V and RS > 0 ohm -> mixed gate bias (VGS = -VGG - ID*RS).")
    lines.append("")

    # -------------------------------------------------------- transfer check
    if transfer_vgs is not None:
        id_check = jfet.id_at(transfer_vgs)
        lines.append(f"[2] TRANSFER CHECK at VGS = {vol(transfer_vgs)}")
        lines.append(f"  Shockley: ID = IDSS * (1 - VGS/VP)^2")
        lines.append(
            f"          ID = {jfet.idss * 1e3:.4g} mA * (1 - ({transfer_vgs:.4g} V)/"
            f"({jfet.vp:.4g} V))^2 = {cur(id_check)}"
        )
        if transfer_vgs <= jfet.vp:
            lines.append("  VGS <= VP -> CUTOFF: the channel is pinched off, ID = 0 A.")
        elif transfer_vgs == 0.0:
            lines.append("  VGS = 0 V -> ID = IDSS (maximum drain current).")
        lines.append("")

    if result is None:
        lines.append("[3] TRANSFER TABLE")
        rows = jfet.transfer_table(points)
        lines.append(f"  {points} points from VGS = {vol(jfet.vp)} (cutoff) to VGS = 0 V")
        lines.append(f"  First: VGS = {rows[0][0]:.4g} V -> ID = {cur(rows[0][1])}")
        lines.append(f"  Last : VGS = {rows[-1][0]:.4g} V -> ID = {cur(rows[-1][1])}")
        lines.append("")
        lines.append("[4] MODEL LIMITATIONS")
        for item in MODEL_LIMITATIONS:
            lines.append(f"  - {item}")
        lines.append("")
        if files:
            lines.append("[5] OUTPUT FILES")
            for path in files:
                lines.append(f"  {path}")
            lines.append("")
        return "\n".join(lines)

    # -------------------------------------------------------------- Q-point
    lines.append("[2] Q-POINT (quiescent operating point)")
    lines.append(f"  VGSQ = {vol(result.vgsq)}")
    lines.append(f"  IDQ  = {cur(result.idq)}")
    lines.append(f"  VDSQ = {vol(result.vdsq)}")
    lines.append(f"  VD   = {vol(result.vd)}")
    lines.append(f"  VS   = {vol(result.vs)}")
    lines.append(
        f"  VDS(sat,min) = VGSQ - VP = {result.vgsq:.4g} V - ({jfet.vp:.4g} V) "
        f"= {vol(result.vds_sat_min)}"
    )
    lines.append("")

    # ------------------------------------------------------- region verdict
    lines.append("[3] REGION STATUS")
    lines.append(f"  Region: {REGION_LABELS[result.region]}")
    if result.region == SATURATION:
        lines.append(
            f"  Check : VDS = {result.vdsq:.4g} V >= VDS(sat,min) = {result.vds_sat_min:.4g} V -> PASS"
        )
        lines.append("  Verdict: Shockley model APPLICABLE for this Q-point.")
    elif result.region == "ohmic":
        lines.append(
            f"  Check : VDS = {result.vdsq:.4g} V < VDS(sat,min) = {result.vds_sat_min:.4g} V -> FAIL"
        )
        lines.append("  Verdict: Shockley model NOT APPLICABLE (ohmic/triode); do not trust IDQ.")
    else:
        lines.append(f"  Check : VGS = {result.vgsq:.4g} V <= VP = {jfet.vp:.4g} V -> cutoff")
        lines.append("  Verdict: channel is off, IDQ = 0 A.")
    lines.append("")

    # ------------------------------------------------------------ residuals
    lines.append("[4] NUMERICAL RESIDUALS (should be ~ 0)")
    lines.append(
        f"  r1 = IDQ - IDSS(1 - VGSQ/VP)^2 = {fmt_sci(result.residual_shockley, 'A')}"
    )
    lines.append(
        f"  r2 = VGSQ + VGG + IDQ*RS       = {fmt_sci(result.residual_bias, 'V')}"
    )
    lines.append(
        f"  Bisection: {result.iterations} iterations, final bracket width "
        f"{result.bracket_width:.2e} A"
    )
    lines.append("")

    # ------------------------------------------------------------- warnings
    lines.append("[5] WARNINGS")
    if result.warnings:
        for warning in result.warnings:
            lines.append(f"  ! {warning}")
    else:
        lines.append("  none")
    lines.append("")

    # ---------------------------------------------------------- limitations
    lines.append("[6] MODEL LIMITATIONS")
    for item in MODEL_LIMITATIONS:
        lines.append(f"  - {item}")
    lines.append("")

    if files:
        lines.append("[7] OUTPUT FILES")
        for path in files:
            lines.append(f"  {path}")
        lines.append("")

    return "\n".join(lines)


def write_transfer_csv(rows: list[tuple[float, float]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["vgs_v", "id_a", "id_ma"])
        for vgs, current in rows:
            writer.writerow([f"{vgs:.6f}", f"{current:.9e}", f"{current * 1e3:.6f}"])
