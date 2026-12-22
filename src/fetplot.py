"""Lab 06 engineering graphs.

Two panels, as the handout requires:

* **A** - device transfer characteristic and the circuit bias line on the same
  ``(VGS, ID)`` axes.  Their intersection *is* the Q-point.
* **B** - the DC drain load line on ``(VDS, ID)`` with the Q-point placed on
  it, plus the saturation boundary ``VDS = VGS - VP`` (or ``- VT``) so the
  ohmic region is visibly excluded.

The Shockley curve is never drawn against the load line: they live on
different axes and mixing them is the classic graphical error the handout
warns about (ER-04).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from .fet_device import FETDevice  # noqa: E402
from .fetbias import (  # noqa: E402
    CUTOFF,
    FEEDBACK,
    FIXED,
    INVALID,
    METHOD_LABELS,
    OHMIC,
    SATURATION,
    QPoint,
)

TEAL = "#0f6f6a"
BROWN = "#b45309"
ORANGE = "#c2410c"
BLUE = "#1d4ed8"
GREY = "#64748b"


def _status_color(status: str) -> str:
    if status == SATURATION:
        return "#0f7a4d"
    if status == CUTOFF:
        return "#64748b"
    return "#a3282c"


def _saturation_curve(device: FETDevice, id_top: float, points: int = 240):
    """``(VDS(sat), ID)`` pairs, i.e. the boundary of the saturation region."""
    lo, hi = device.gate_window()
    xs: list[float] = []
    ys: list[float] = []
    for index in range(points + 1):
        vgs = lo + (hi - lo) * index / points
        current = device.id_at(vgs)
        if current > id_top * 1.25:
            break
        xs.append(device.vds_sat(vgs))
        ys.append(current * 1e3)
    return xs, ys


def save_qpoint_plot(*, point: QPoint, path: Path, points: int = 241) -> Path:
    """Render the two required graphs and save them as one PNG."""
    device = point.device
    spec = point.spec

    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(13.6, 5.9), dpi=140)
    fig.subplots_adjust(wspace=0.26)

    # ---------------------------------------------------------------- panel A
    win_lo, win_hi = device.gate_window()
    if device.is_shockley:
        lo_a, hi_a = win_lo, win_hi if device.kind == "jfet" else max(0.0, point.vgsq) + 0.75
    else:
        lo_a, hi_a = win_lo, max(point.vgsq, win_lo + 0.5) + 0.75
    if point.vgsq < lo_a:
        lo_a = point.vgsq - 0.12 * (hi_a - lo_a)
    span_a = hi_a - lo_a
    x_lo, x_hi = lo_a - 0.07 * span_a, hi_a + 0.09 * span_a
    id_top = max(device.id_at(hi_a), point.idq) * 1e3 * 1.08  # mA, same unit as the axis
    id_top = max(id_top, 1e-6)

    rows = device.transfer_table(points, lo_a, hi_a)
    ax_a.plot(
        [row[0] for row in rows],
        [row[1] * 1e3 for row in rows],
        color=TEAL,
        lw=2.6,
        label=f"Device: {device.equation()}",
        zorder=3,
    )

    # Bias line (two points are enough: it is a straight line).
    if point.b > 0.0:
        bx = [point.a, point.a - point.b * (id_top / 1e3)]
        by = [0.0, id_top]
    else:
        bx = [point.a, point.a]
        by = [0.0, id_top]
    ax_a.plot(bx, by, color=BROWN, lw=1.9, ls="--", label=f"Circuit: {spec.line_label()}", zorder=2)

    # Threshold / pinch-off marker.
    ax_a.axvline(device.threshold, color=GREY, lw=1.0, ls=":")
    ax_a.text(
        device.threshold,
        id_top * 0.97,
        f"  {device.threshold_name} = {device.threshold:g} V",
        color=GREY,
        fontsize=8.5,
        va="top",
        ha="left",
    )

    if point.status != INVALID:
        ax_a.plot(
            [point.vgsq],
            [point.idq * 1e3],
            "o",
            ms=10,
            color=ORANGE,
            mec="white",
            mew=1.5,
            zorder=6,
            label=f"Q  ({point.vgsq:+.3f} V, {point.idq * 1e3:.4g} mA)",
        )
        ax_a.annotate(
            "Q",
            xy=(point.vgsq, point.idq * 1e3),
            xytext=(11, 9),
            textcoords="offset points",
            fontsize=13,
            fontweight="bold",
            color=ORANGE,
        )
        ax_a.plot([point.vgsq, point.vgsq], [0, point.idq * 1e3], color=ORANGE, lw=0.9, ls=":", zorder=1)
        ax_a.plot([x_lo, point.vgsq], [point.idq * 1e3, point.idq * 1e3], color=ORANGE, lw=0.9, ls=":", zorder=1)

    ax_a.set_xlim(x_lo, x_hi)
    ax_a.set_ylim(-0.04 * id_top, 1.1 * id_top)
    ax_a.set_xlabel(r"$V_{GS}$ (V)")
    ax_a.set_ylabel(r"$I_D$ (mA)")
    ax_a.set_title("A · Transfer characteristic × bias line", fontsize=11, loc="left", color="#103658")
    ax_a.grid(True, ls=":", lw=0.7, color="#cbd5e1")
    ax_a.legend(loc="upper left", fontsize=8.2, framealpha=0.95)

    # ---------------------------------------------------------------- panel B
    i_supply = spec.vdd / (spec.rd + spec.rs) if (spec.rd + spec.rs) > 0 else 0.0
    y_top = max(i_supply * 1e3, point.idq * 1e3) * 1.15

    ax_b.plot(
        [0.0, spec.vdd],
        [i_supply * 1e3, 0.0],
        color=BLUE,
        lw=2.0,
        label=(
            "Load line: "
            + f"$V_{{DS}} = {spec.vdd:g} - I_D \\cdot {(spec.rd + spec.rs) / 1e3:g}\\,\\mathrm{{k}}\\Omega$"
        ),
        zorder=2,
    )

    bx, by = _saturation_curve(device, y_top / 1e3)
    if bx:
        ax_b.plot(bx, by, color=GREY, lw=1.2, ls="--", label=r"saturation edge $V_{DS}=V_{GS}-V_P$" if device.is_shockley else r"saturation edge $V_{DS}=V_{GS}-V_T$", zorder=2)
        ax_b.fill_between(bx, 0, by, color="#fde8e4", alpha=0.55, zorder=0)
        ax_b.text(
            max(bx) * 0.06,
            max(by) * 0.16,
            "ohmic / triode\n(model not valid)",
            fontsize=8,
            color="#a3282c",
            ha="left",
            va="bottom",
        )

    if point.status != INVALID:
        ax_b.plot(
            [point.vdsq],
            [point.idq * 1e3],
            "o",
            ms=10,
            color=ORANGE,
            mec="white",
            mew=1.5,
            zorder=6,
            label=f"Q  ({point.vdsq:.3f} V, {point.idq * 1e3:.4g} mA)",
        )
        ax_b.annotate(
            "Q",
            xy=(point.vdsq, point.idq * 1e3),
            xytext=(11, 9),
            textcoords="offset points",
            fontsize=13,
            fontweight="bold",
            color=ORANGE,
        )
        ax_b.plot([point.vdsq, point.vdsq], [0, point.idq * 1e3], color=ORANGE, lw=0.9, ls=":", zorder=1)
        ax_b.plot([0, point.vdsq], [point.idq * 1e3, point.idq * 1e3], color=ORANGE, lw=0.9, ls=":", zorder=1)

    ax_b.set_xlim(0, spec.vdd * 1.04)
    ax_b.set_ylim(0, y_top)
    ax_b.set_xlabel(r"$V_{DS}$ (V)")
    ax_b.set_ylabel(r"$I_D$ (mA)")
    ax_b.set_title("B · DC drain load line + Q", fontsize=11, loc="left", color="#103658")
    ax_b.grid(True, ls=":", lw=0.7, color="#cbd5e1")
    ax_b.legend(loc="upper right", fontsize=8.2, framealpha=0.95)

    # ------------------------------------------------------------- status box
    verdict = {
        SATURATION: "model valid: Q confirmed in saturation",
        OHMIC: "region not covered: do NOT trust IDQ",
        CUTOFF: "cutoff: IDQ = 0 A",
        INVALID: "input invalid: no Q-point claimed",
    }.get(point.status, point.status)
    fig.suptitle(
        f"{device.label} · {METHOD_LABELS[spec.method]}   |   "
        f"IDQ = {point.idq * 1e3:.4g} mA, VGSQ = {point.vgsq:+.4g} V, "
        f"VDSQ = {point.vdsq:.4g} V   |   {verdict}",
        fontsize=10.5,
        color=_status_color(point.status),
        y=0.995,
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def save_sweep_plot(*, rows, parameter: str, path: Path, unit: str = "") -> Path:
    """Q-point versus one parameter, for the parameter-study evidence."""
    values = [row[0] for row in rows]
    idq = [row[1].idq * 1e3 for row in rows]
    vgsq = [row[1].vgsq for row in rows]
    vdsq = [row[1].vdsq for row in rows]

    fig, (ax_id, ax_v) = plt.subplots(1, 2, figsize=(11.0, 3.6), dpi=140)
    ax_id.plot(values, idq, "o-", color=TEAL, lw=2.0, ms=6)
    ax_id.set_xlabel(f"{parameter.upper()} ({unit})" if unit else parameter.upper())
    ax_id.set_ylabel(r"$I_{DQ}$ (mA)")
    ax_id.set_title(f"IDQ vs {parameter.upper()}", fontsize=10, loc="left", color="#103658")
    ax_id.grid(True, ls=":", lw=0.7, color="#cbd5e1")

    ax_v.plot(values, vgsq, "s-", color=BROWN, lw=1.8, ms=5, label=r"$V_{GSQ}$ (V)")
    ax_v.plot(values, vdsq, "^-", color=BLUE, lw=1.8, ms=5, label=r"$V_{DSQ}$ (V)")
    ax_v.set_xlabel(f"{parameter.upper()} ({unit})" if unit else parameter.upper())
    ax_v.set_ylabel("V")
    ax_v.set_title(f"VGSQ / VDSQ vs {parameter.upper()}", fontsize=10, loc="left", color="#103658")
    ax_v.grid(True, ls=":", lw=0.7, color="#cbd5e1")
    ax_v.legend(fontsize=8.5)

    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path
