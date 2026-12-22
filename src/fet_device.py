"""FET device laws for the three families used in Lab 06.

Two model equations cover all nine required cases:

* **JFET** and **d-MOSFET** (depletion) use the Shockley square law

      ID = IDSS * (1 - VGS / VP)^2      VP = VGS(off) < 0, IDSS > 0

  A JFET is only valid for ``VP <= VGS <= 0 V`` (a positive VGS would forward
  bias the gate junction).  A d-MOSFET is built to work with ``VGS > 0`` as
  well, so the same equation is used over a wider gate window.

* **e-MOSFET** (enhancement) uses the threshold square law

      ID = K * (VGS - VT)^2            for VGS > VT
      ID = 0                           for VGS <= VT   (cutoff)

The device object knows its own valid gate window, its saturation boundary
``VDS(sat) = VGS - VP`` (or ``VGS - VT``) and how to draw its transfer curve,
so the bias solver never needs a per-device special case.
"""

from __future__ import annotations

from dataclasses import dataclass

JFET = "jfet"
DMOS = "dmos"
EMOS = "emos"

KINDS = (JFET, DMOS, EMOS)

KIND_LABELS = {
    JFET: "JFET (N-channel)",
    DMOS: "d-MOSFET / depletion (N-channel)",
    EMOS: "e-MOSFET / enhancement (N-channel)",
}

KIND_SHORT = {JFET: "JFET", DMOS: "d-MOSFET", EMOS: "e-MOSFET"}

#: A real depletion MOSFET forward-biases its gate junction above ~0.5 V.
DMOS_GATE_WARN_V = 0.5

ID_TOL = 1e-15  # A, treated as "no current"


class ModelError(ValueError):
    """Raised when a parameter or operating point is outside the model."""


@dataclass(frozen=True)
class FETDevice:
    """DC model parameters of one N-channel FET, in SI units."""

    kind: str
    idss: float = 8e-3  # A   (JFET / d-MOSFET)
    vp: float = -4.0  # V   (JFET / d-MOSFET), must be < 0
    vt: float = 2.0  # V   (e-MOSFET), must be > 0
    k: float = 1e-3  # A/V^2 (e-MOSFET)

    # ---------------------------------------------------------------- checks
    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ModelError(f"unknown FET kind '{self.kind}' (use one of: {', '.join(KINDS)})")
        if self.kind in (JFET, DMOS):
            if not self.idss > 0.0:
                raise ModelError(f"IDSS must be > 0 A (got {self.idss:g} A)")
            if self.vp >= 0.0:
                raise ModelError(
                    f"VP must be < 0 V for an N-channel {KIND_SHORT[self.kind]} "
                    f"(got {self.vp:g} V); VP = 0 V divides by zero"
                )
        else:
            if not self.k > 0.0:
                raise ModelError(f"K must be > 0 A/V^2 (got {self.k:g} A/V^2)")
            if self.vt < 0.0:
                raise ModelError(f"VT must be >= 0 V for an N-channel e-MOSFET (got {self.vt:g} V)")

    # ------------------------------------------------------------- identity
    @property
    def is_shockley(self) -> bool:
        """True for the two devices described by IDSS / VP."""
        return self.kind in (JFET, DMOS)

    @property
    def label(self) -> str:
        return KIND_LABELS[self.kind]

    @property
    def short_label(self) -> str:
        return KIND_SHORT[self.kind]

    @property
    def threshold(self) -> float:
        """VP for Shockley devices, VT for the e-MOSFET."""
        return self.vp if self.is_shockley else self.vt

    @property
    def threshold_name(self) -> str:
        return "VP" if self.is_shockley else "VT"

    @property
    def law_name(self) -> str:
        return "Shockley square law" if self.is_shockley else "threshold square law"

    def equation(self) -> str:
        if self.is_shockley:
            return "ID = IDSS * (1 - VGS/VP)^2"
        return "ID = K * (VGS - VT)^2"

    def parameters_text(self) -> str:
        if self.is_shockley:
            return f"IDSS = {self.idss * 1e3:g} mA, VP = {self.vp:g} V"
        return f"VT = {self.vt:g} V, K = {self.k * 1e3:g} mA/V^2"

    # ------------------------------------------------------------ the model
    def gate_window(self) -> tuple[float, float]:
        """Valid VGS window of the model, as ``(low, high)`` in volts."""
        if self.kind == JFET:
            return (self.vp, 0.0)
        if self.kind == DMOS:
            return (self.vp, max(0.0, -self.vp))
        # e-MOSFET: the law only exists above VT; the window is open ended,
        # 5 V above VT is plenty for any bias network in this lab.
        return (self.vt, self.vt + 5.0)

    def in_range(self, vgs: float) -> bool:
        low, high = self.gate_window()
        return low < vgs <= high

    def id_at(self, vgs: float) -> float:
        """Drain current in amperes for a given gate-source voltage."""
        if self.kind == JFET and vgs > 0.0:
            raise ModelError(
                f"VGS = {vgs:g} V > 0 V: a JFET gate junction would be forward biased; "
                "the Shockley model is only valid for VP <= VGS <= 0 V"
            )
        if self.is_shockley:
            if vgs <= self.vp:
                return 0.0
            return self.idss * (1.0 - vgs / self.vp) ** 2
        if vgs <= self.vt:
            return 0.0
        return self.k * (vgs - self.vt) ** 2

    def vds_sat(self, vgs: float) -> float:
        """Minimum VDS that keeps the device in saturation."""
        return vgs - self.threshold

    def id_max(self) -> float:
        """Largest current the model can deliver inside its gate window."""
        return self.id_at(self.gate_window()[1])

    def transfer_table(
        self, points: int = 241, vgs_lo: float | None = None, vgs_hi: float | None = None
    ) -> list[tuple[float, float]]:
        """Return ``(VGS, ID)`` pairs across the requested gate window."""
        if points < 2:
            raise ValueError("points must be >= 2")
        low, high = self.gate_window()
        lo = low if vgs_lo is None else vgs_lo
        hi = high if vgs_hi is None else vgs_hi
        if hi <= lo:
            raise ModelError(f"transfer window is empty ({lo:g} V .. {hi:g} V)")
        step = (hi - lo) / (points - 1)
        return [(lo + index * step, self.id_at(lo + index * step)) for index in range(points)]

    def cutoff_note(self) -> str:
        if self.is_shockley:
            return f"VGS <= VP = {self.vp:g} V"
        return f"VGS <= VT = {self.vt:g} V"
