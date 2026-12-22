"""Unit conversion and formatting helpers.

All internal calculations use SI base units (A, V, ohm).  Values are
converted only at the CLI boundary, so mixed units such as mA with ohm
never reach the model equations.
"""

from __future__ import annotations

CURRENT_UNITS = {"a": 1.0, "ma": 1e-3, "ua": 1e-6}
VOLTAGE_UNITS = {"v": 1.0, "mv": 1e-3}
RESISTANCE_UNITS = {"ohm": 1.0, "kohm": 1e3, "mohm": 1e6}
#: e-MOSFET conduction parameter K, in A/V^2.
GAIN_UNITS = {"a_per_v2": 1.0, "ma_per_v2": 1e-3}

CURRENT_LABELS = {"a": "A", "ma": "mA", "ua": "uA"}
VOLTAGE_LABELS = {"v": "V", "mv": "mV"}
RESISTANCE_LABELS = {"ohm": "ohm", "kohm": "kohm", "mohm": "mohm"}
GAIN_LABELS = {"a_per_v2": "A/V²", "ma_per_v2": "mA/V²"}


class UnitError(ValueError):
    """Raised when a unit string is not supported."""


def _normalise(unit: str) -> str:
    return unit.strip().lower().replace("\u00b5", "u").replace("\u03bc", "u")


def to_si(value: float, unit: str, table: dict, label: str) -> float:
    """Convert ``value`` given in ``unit`` to SI base units."""
    key = _normalise(unit)
    if key not in table:
        allowed = ", ".join(sorted(table))
        raise UnitError(f"{label}: unit '{unit}' is not supported (use one of: {allowed})")
    return value * table[key]


def from_si(value_si: float, unit: str, table: dict) -> float:
    return value_si / table[unit]


def auto_decimals(value: float) -> int:
    """Pick a readable number of decimals for the magnitude of ``value``."""
    magnitude = abs(value)
    if magnitude == 0.0:
        return 3
    if magnitude >= 100.0:
        return 1
    if magnitude >= 10.0:
        return 2
    if magnitude >= 1.0:
        return 3
    if magnitude >= 0.01:
        return 4
    return 6


def fmt(value_si: float, unit: str, table: dict, labels: dict) -> str:
    """Format an SI value in the requested display unit, with the unit label."""
    value = from_si(value_si, unit, table)
    return f"{value:.{auto_decimals(value)}f} {labels[unit]}"


def fmt_sci(value_si: float, unit_label: str) -> str:
    """Format a small SI value in scientific notation (used for residuals)."""
    if abs(value_si) < 1e-12:
        return f"0 {unit_label}"
    return f"{value_si:.3e} {unit_label}"
