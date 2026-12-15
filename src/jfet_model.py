"""Shockley transfer model for an N-channel JFET (DC, saturation region).

    ID = IDSS * (1 - VGS / VP)^2        for  VP <= VGS <= 0 V

Outside that window the model is not valid:

* ``VGS <= VP``  -> cutoff, ID = 0 A (still reported, not an error)
* ``VGS > 0``    -> forward gate bias, outside this lab's scope (error)
"""

from __future__ import annotations

from dataclasses import dataclass


class ModelError(ValueError):
    """Raised when a parameter or operating point is outside the model."""


@dataclass(frozen=True)
class JFET:
    """N-channel JFET DC parameters in SI units."""

    idss: float  # A
    vp: float  # V, must be < 0 for an N-channel device

    def __post_init__(self) -> None:
        if not self.idss > 0.0:
            raise ModelError(f"IDSS must be > 0 A (got {self.idss:g} A)")
        if self.vp >= 0.0:
            raise ModelError(
                f"VP must be < 0 V for an N-channel JFET (got {self.vp:g} V); "
                "VP = 0 V divides by zero and VP > 0 V is outside the model"
            )

    def in_range(self, vgs: float) -> bool:
        return self.vp < vgs <= 0.0

    def id_at(self, vgs: float) -> float:
        """Drain current in amperes for a given gate-source voltage."""
        if vgs > 0.0:
            raise ModelError(
                f"VGS = {vgs:g} V is > 0 V: forward gate bias is outside this lab's "
                "model (valid range VP <= VGS <= 0 V)"
            )
        if vgs <= self.vp:
            return 0.0
        return self.idss * (1.0 - vgs / self.vp) ** 2

    def transfer_table(self, points: int = 201) -> list[tuple[float, float]]:
        """Return ``(VGS, ID)`` pairs from VGS = VP up to VGS = 0 V."""
        if points < 2:
            raise ValueError("points must be >= 2")
        step = -self.vp / (points - 1)
        rows: list[tuple[float, float]] = []
        for index in range(points):
            vgs = self.vp + index * step
            if index == points - 1:
                vgs = 0.0
            rows.append((vgs, self.id_at(vgs)))
        return rows
