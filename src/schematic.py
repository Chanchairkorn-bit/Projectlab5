"""Inline SVG schematics for the nine Lab 06 circuits.

The drawing is intentionally schematic but it must not lie: the device symbol
changes with the FET family (JFET / depletion MOSFET / enhancement MOSFET),
the gate network changes with the bias method, and RG is only drawn where it
actually appears in the circuit (self-bias and the drain-to-gate feedback).
"""

from __future__ import annotations

from .fet_device import DMOS, EMOS, JFET, KIND_SHORT
from .fetbias import DIVIDER, FEEDBACK, FIXED, SELF

INK = "#17344b"
WIRE = "#334155"
ACCENT = "#07766e"
MUTED = "#64748b"


def _res_v(cx: float, y1: float, y2: float, label: str = "", side: int = 1) -> str:
    """Vertical resistor between y1 (top) and y2 (bottom)."""
    cy = 0.5 * (y1 + y2)
    body = 20.0
    parts = [
        f'<line x1="{cx}" y1="{y1}" x2="{cx}" y2="{cy - body}" stroke="{WIRE}" stroke-width="2"/>',
        f'<rect x="{cx - 8}" y="{cy - body}" width="16" height="{2 * body}" rx="2" fill="#fff" stroke="{INK}" stroke-width="2"/>',
        f'<line x1="{cx}" y1="{cy + body}" x2="{cx}" y2="{y2}" stroke="{WIRE}" stroke-width="2"/>',
    ]
    if label:
        parts.append(
            f'<text x="{cx + 14 * side}" y="{cy + 4}" font-size="11" fill="{MUTED}" '
            f'text-anchor="{"start" if side > 0 else "end"}">{label}</text>'
        )
    return "".join(parts)


def _res_h(cy: float, x1: float, x2: float, label: str = "") -> str:
    """Horizontal resistor between x1 (left) and x2 (right)."""
    cx = 0.5 * (x1 + x2)
    body = 20.0
    parts = [
        f'<line x1="{x1}" y1="{cy}" x2="{cx - body}" y2="{cy}" stroke="{WIRE}" stroke-width="2"/>',
        f'<rect x="{cx - body}" y="{cy - 8}" width="{2 * body}" height="16" rx="2" fill="#fff" stroke="{INK}" stroke-width="2"/>',
        f'<line x1="{cx + body}" y1="{cy}" x2="{x2}" y2="{cy}" stroke="{WIRE}" stroke-width="2"/>',
    ]
    if label:
        parts.append(
            f'<text x="{cx}" y="{cy - 13}" font-size="11" fill="{MUTED}" text-anchor="middle">{label}</text>'
        )
    return "".join(parts)


def _ground(x: float, y: float) -> str:
    return (
        f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y + 6}" stroke="{WIRE}" stroke-width="2"/>'
        f'<line x1="{x - 11}" y1="{y + 6}" x2="{x + 11}" y2="{y + 6}" stroke="{WIRE}" stroke-width="2.4"/>'
        f'<line x1="{x - 6}" y1="{y + 11}" x2="{x + 6}" y2="{y + 11}" stroke="{WIRE}" stroke-width="2.4"/>'
        f'<line x1="{x - 2.5}" y1="{y + 16}" x2="{x + 2.5}" y2="{y + 16}" stroke="{WIRE}" stroke-width="2.4"/>'
    )


def _battery(x: float, y: float, label: str = "VGG") -> str:
    """Gate battery: long plate on top, short plate below, then to ground."""
    return (
        f'<line x1="{x}" y1="{y - 16}" x2="{x}" y2="{y - 5}" stroke="{WIRE}" stroke-width="2"/>'
        f'<line x1="{x - 13}" y1="{y - 5}" x2="{x + 13}" y2="{y - 5}" stroke="{INK}" stroke-width="2.4"/>'
        f'<line x1="{x - 7}" y1="{y + 1}" x2="{x + 7}" y2="{y + 1}" stroke="{INK}" stroke-width="2.4"/>'
        f'<line x1="{x}" y1="{y + 1}" x2="{x}" y2="{y + 14}" stroke="{WIRE}" stroke-width="2"/>'
        f'<text x="{x + 18}" y="{y - 2}" font-size="11" fill="{MUTED}">{label}</text>'
    )


def _dot(x: float, y: float) -> str:
    return f'<circle cx="{x}" cy="{y}" r="3.4" fill="{WIRE}"/>'


def _device(kind: str, cx: float, cy: float) -> str:
    """Three-terminal FET symbol; pins land on (cx, cy-30), (cx, cy+30), (cx-32, cy)."""
    ch = cx - 4
    g = cx - 11
    top = cy - 20
    bot = cy + 20
    parts = [
        # drain / source leads
        f'<polyline points="{cx},{cy - 30} {cx},{top} {ch},{top}" fill="none" stroke="{WIRE}" stroke-width="2"/>',
        f'<polyline points="{cx},{cy + 30} {cx},{bot} {ch},{bot}" fill="none" stroke="{WIRE}" stroke-width="2"/>',
        # gate lead
        f'<line x1="{cx - 32}" y1="{cy}" x2="{g}" y2="{cy}" stroke="{WIRE}" stroke-width="2"/>',
    ]

    label = (
        f'<text x="{cx + 16}" y="{cy - 8}" font-size="11" fill="{ACCENT}" '
        f'text-anchor="start" font-weight="700">{KIND_SHORT[kind]}</text>'
    )

    if kind == JFET:
        # Continuous channel bar, gate arrow pointing into the channel (N-channel).
        parts += [
            f'<line x1="{ch}" y1="{top}" x2="{ch}" y2="{bot}" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>',
            f'<line x1="{g}" y1="{cy - 13}" x2="{g}" y2="{cy + 13}" stroke="{INK}" stroke-width="2.6"/>',
            f'<line x1="{g}" y1="{cy}" x2="{ch - 1}" y2="{cy}" stroke="{INK}" stroke-width="2"/>',
            f'<polygon points="{ch - 1},{cy} {ch - 9},{cy - 4} {ch - 9},{cy + 4}" fill="{INK}"/>',
            label,
        ]
    elif kind == DMOS:
        # Continuous (depletion) channel, insulated gate, substrate arrow to the channel.
        parts += [
            f'<line x1="{ch}" y1="{top}" x2="{ch}" y2="{bot}" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>',
            f'<line x1="{g}" y1="{cy - 14}" x2="{g}" y2="{cy + 14}" stroke="{INK}" stroke-width="2.6"/>',
            f'<line x1="{ch}" y1="{cy}" x2="{cx + 8}" y2="{cy}" stroke="{INK}" stroke-width="2"/>',
            f'<polygon points="{ch},{cy} {ch + 8},{cy - 4} {ch + 8},{cy + 4}" fill="{INK}"/>',
            f'<polyline points="{cx + 8},{cy} {cx + 8},{bot} {ch},{bot}" fill="none" stroke="{INK}" stroke-width="1.6"/>',
            label,
        ]
    else:
        # Broken (enhancement) channel: three segments.
        parts += [
            f'<line x1="{ch}" y1="{top}" x2="{ch}" y2="{cy - 8}" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>',
            f'<line x1="{ch}" y1="{cy - 5}" x2="{ch}" y2="{cy + 5}" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>',
            f'<line x1="{ch}" y1="{cy + 8}" x2="{ch}" y2="{bot}" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>',
            f'<line x1="{g}" y1="{cy - 14}" x2="{g}" y2="{cy + 14}" stroke="{INK}" stroke-width="2.6"/>',
            f'<line x1="{ch}" y1="{cy}" x2="{cx + 8}" y2="{cy}" stroke="{INK}" stroke-width="2"/>',
            f'<polygon points="{ch},{cy} {ch + 8},{cy - 4} {ch + 8},{cy + 4}" fill="{INK}"/>',
            f'<polyline points="{cx + 8},{cy} {cx + 8},{bot} {ch},{bot}" fill="none" stroke="{INK}" stroke-width="1.6"/>',
            label,
        ]

    # pin labels
    parts.append(f'<text x="{cx - 6}" y="{cy - 32}" font-size="10" fill="{MUTED}" text-anchor="end">D</text>')
    parts.append(f'<text x="{cx - 6}" y="{cy + 38}" font-size="10" fill="{MUTED}" text-anchor="end">S</text>')
    parts.append(f'<text x="{cx - 36}" y="{cy - 6}" font-size="10" fill="{MUTED}" text-anchor="end">G</text>')
    return "".join(parts)


def build_svg(kind: str, method: str, vdd_text: str = "") -> str:
    """Return a complete ``<svg>`` element for the chosen device and bias method."""
    cx = 252.0
    cy = 150.0
    rail_y = 30.0
    ground_y = 246.0
    rail_left = 126.0 if method == DIVIDER else cx
    rail_right = 326.0

    parts: list[str] = [
        f'<line x1="{rail_left}" y1="{rail_y}" x2="{rail_right}" y2="{rail_y}" stroke="{WIRE}" stroke-width="2"/>',
        f'<circle cx="{rail_right}" cy="{rail_y}" r="3.6" fill="{WIRE}"/>',
        f'<text x="{rail_right - 6}" y="{rail_y - 10}" font-size="12" fill="{INK}" text-anchor="end" font-weight="700">VDD'
        + (f" = {vdd_text}" if vdd_text else "")
        + "</text>",
    ]

    # Drain resistor RD and the wire to the drain pin.
    parts.append(_res_v(cx, rail_y, cy - 30, "RD", side=1))
    parts.append(_dot(cx, cy - 42) if method == FEEDBACK else "")
    parts.append(f'<text x="{cx}" y="{rail_y - 10}" font-size="0"> </text>')

    # Device.
    parts.append(_device(kind, cx, cy))

    # Source leg: fixed and feedback have the source grounded, the others use RS.
    if method in (FIXED, FEEDBACK):
        parts.append(f'<line x1="{cx}" y1="{cy + 30}" x2="{cx}" y2="{ground_y}" stroke="{WIRE}" stroke-width="2"/>')
    else:
        parts.append(_res_v(cx, cy + 30, ground_y, "RS", side=1))
    parts.append(_ground(cx, ground_y))

    # Gate network.
    gate_x = cx - 32
    gx = 126.0
    if method == FIXED:
        parts += [
            f'<line x1="{gate_x}" y1="{cy}" x2="{gx}" y2="{cy}" stroke="{WIRE}" stroke-width="2"/>',
            _battery(gx, cy + 34, "VGG"),
            _ground(gx, cy + 48),
        ]
    elif method == SELF:
        parts += [
            f'<line x1="{gate_x}" y1="{cy}" x2="{gx}" y2="{cy}" stroke="{WIRE}" stroke-width="2"/>',
            _res_v(gx, cy, ground_y, "RG", side=-1),
            _ground(gx, ground_y),
        ]
    elif method == DIVIDER:
        parts += [
            _res_v(gx, rail_y, cy, "R1", side=-1),
            _dot(gx, cy),
            f'<line x1="{gx}" y1="{cy}" x2="{gate_x}" y2="{cy}" stroke="{WIRE}" stroke-width="2"/>',
            _res_v(gx, cy, ground_y, "R2", side=-1),
            _ground(gx, ground_y),
        ]
    else:  # FEEDBACK
        tap_y = cy - 40
        parts += [
            f'<polyline points="{gate_x},{cy} {52},{cy} {52},{tap_y} {96},{tap_y}" fill="none" stroke="{WIRE}" stroke-width="2"/>',
            _res_h(tap_y, 96, 150, "RG"),
            f'<line x1="150" y1="{tap_y}" x2="{cx}" y2="{tap_y}" stroke="{WIRE}" stroke-width="2"/>',
        ]

    # Supply arrow note + reference.
    parts.append(
        f'<text x="8" y="16" font-size="10" fill="{MUTED}">All voltages measured to ground (0 V)</text>'
    )
    parts.append(f'<text x="8" y="284" font-size="11" fill="{INK}">{KIND_SHORT[kind]} · '
                 + {FIXED: "fixed bias", SELF: "self-bias", DIVIDER: "voltage divider", FEEDBACK: "drain-to-gate feedback"}[method]
                 + "</text>")

    return (
        '<svg viewBox="0 0 360 292" xmlns="http://www.w3.org/2000/svg" role="img" '
        f'aria-label="schematic: {KIND_SHORT[kind]} {method}" style="width:100%;height:auto">'
        + "".join(parts)
        + "</svg>"
    )
