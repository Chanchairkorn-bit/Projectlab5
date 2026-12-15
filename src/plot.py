"""Transfer-characteristic plot: Shockley curve, bias line and Q-point."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: works without a display / in CI

import matplotlib.pyplot as plt  # noqa: E402

from .bias import REGION_LABELS, BiasResult  # noqa: E402
from .jfet_model import JFET  # noqa: E402


def save_transfer_plot(
    *,
    jfet: JFET,
    path: Path,
    result: BiasResult | None = None,
    vgg: float = 0.0,
    rs: float = 0.0,
    points: int = 201,
) -> Path:
    """Render ID (mA) vs VGS (V) and save it as a PNG file."""
    rows = jfet.transfer_table(points)
    vgs = [row[0] for row in rows]
    id_ma = [row[1] * 1e3 for row in rows]
    idss_ma = jfet.idss * 1e3

    fig, ax = plt.subplots(figsize=(9.2, 5.6), dpi=150)
    ax.plot(
        vgs,
        id_ma,
        color="#0f6f6a",
        lw=2.4,
        label=r"Transfer curve  $I_D=I_{DSS}(1-V_{GS}/V_P)^2$",
    )

    if result is not None:
        if rs > 0.0:
            x_start = -vgg - jfet.idss * rs
            x_end = -vgg
            ax.plot(
                [x_start, x_end],
                [idss_ma, 0.0],
                color="#b45309",
                lw=1.7,
                ls="--",
                label=r"Bias line  $V_{GS}=-V_{GG}-I_D R_S$",
            )
        else:
            ax.plot(
                [-vgg, -vgg],
                [0.0, idss_ma],
                color="#b45309",
                lw=1.7,
                ls="--",
                label=r"Fixed gate bias  $V_{GS}=-V_{GG}$",
            )

        ax.plot(
            [result.vgsq],
            [result.idq * 1e3],
            "o",
            ms=9,
            color="#c2410c",
            mec="white",
            mew=1.4,
            zorder=5,
            label=f"Q-point  ({result.vgsq:.3g} V, {result.idq * 1e3:.4g} mA)",
        )
        ax.annotate(
            "Q",
            xy=(result.vgsq, result.idq * 1e3),
            xytext=(10, 8),
            textcoords="offset points",
            fontsize=12,
            fontweight="bold",
            color="#c2410c",
        )

    ax.axvline(jfet.vp, color="#64748b", lw=1.0, ls=":")
    ax.text(
        jfet.vp,
        idss_ma * 1.02,
        f"  VP = {jfet.vp:.3g} V (cutoff)",
        color="#64748b",
        fontsize=8.5,
        va="bottom",
        ha="left",
    )

    ax.set_xlabel(r"$V_{GS}$ (V)")
    ax.set_ylabel(r"$I_D$ (mA)")
    ax.set_title(
        f"N-channel JFET transfer characteristic  "
        f"(IDSS = {idss_ma:.4g} mA, VP = {jfet.vp:.3g} V)"
    )
    ax.grid(True, ls=":", lw=0.7, color="#cbd5e1")
    ax.set_xlim(min(jfet.vp, -vgg - jfet.idss * rs) - 0.35, 0.35)
    ax.set_ylim(-0.03 * idss_ma, 1.12 * idss_ma)

    if result is not None:
        verdict = (
            f"Region: {REGION_LABELS[result.region]}\n"
            f"VDS = {result.vdsq:.4g} V   VDS(sat,min) = {result.vds_sat_min:.4g} V\n"
            f"Shockley model {'APPLICABLE' if result.model_applicable else 'NOT APPLICABLE'}"
        )
        ax.text(
            0.985,
            0.045,
            verdict,
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=8.5,
            bbox=dict(boxstyle="round,pad=0.45", fc="#f8fafc", ec="#94a3b8", lw=0.8),
        )

    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.95)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path
