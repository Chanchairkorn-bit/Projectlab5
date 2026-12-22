"""Web UI for Lab 06 — FET Bias & Q-Point Analyzer (standard library only).

    py run.py fetweb --port 8001      ->  http://127.0.0.1:8001/

Server-rendered HTML + inline SVG schematic + embedded PNG graphs.  Every
number on the page comes from the same ``QPoint`` object that draws the
graphs, so the table, the graphs and the status badge cannot disagree
(ER-03).  No JavaScript is required; one small ``onchange`` submit keeps the
parameter fields in sync with the selected device and bias method.
"""

from __future__ import annotations

import base64
import html
import io
import tempfile
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .ee_cases import CASES
from .fet_device import DMOS, EMOS, JFET, KINDS, KIND_SHORT, FETDevice, ModelError
from .fetbias import (
    CUTOFF,
    DIVIDER,
    FEEDBACK,
    FIXED,
    INVALID,
    METHOD_LABELS,
    METHODS,
    NO_ROOT,
    OHMIC,
    SATURATION,
    SELF,
    STATUS_SHORT,
    SUPPORTED,
    BiasSpec,
    QPoint,
    solve_q,
    sweep,
)
from .fetplot import save_qpoint_plot, save_sweep_plot
from .schematic import build_svg
from .units import (
    CURRENT_LABELS,
    CURRENT_UNITS,
    GAIN_LABELS,
    GAIN_UNITS,
    RESISTANCE_LABELS,
    RESISTANCE_UNITS,
    VOLTAGE_LABELS,
    VOLTAGE_UNITS,
    UnitError,
    to_si,
)

# --------------------------------------------------------------------------
# Form model
# --------------------------------------------------------------------------
DEFAULTS: dict[str, str] = {
    "device": JFET,
    "method": SELF,
    "vdd": "15",
    "vdd_unit": "v",
    "rd": "2",
    "rd_unit": "kohm",
    "rs": "1",
    "rs_unit": "kohm",
    "rg": "1",
    "rg_unit": "mohm",
    "r1": "400",
    "r1_unit": "kohm",
    "r2": "100",
    "r2_unit": "kohm",
    "vgg": "-2",
    "vgg_unit": "v",
    "idss": "8",
    "idss_unit": "ma",
    "vp": "-4",
    "vp_unit": "v",
    "vt": "2",
    "vt_unit": "v",
    "k": "1",
    "k_unit": "ma_per_v2",
}

FIELD_DEFS: dict[str, tuple[str, str, list[str]]] = {
    # name: (label, default unit, unit choices)
    "vdd": ("VDD", "v", ["v", "mv"]),
    "rd": ("RD", "kohm", ["kohm", "ohm"]),
    "rs": ("RS", "kohm", ["kohm", "ohm"]),
    "rg": ("RG", "mohm", ["mohm", "kohm", "ohm"]),
    "r1": ("R1", "kohm", ["kohm", "ohm"]),
    "r2": ("R2", "kohm", ["kohm", "ohm"]),
    "vgg": ("VGG", "v", ["v", "mv"]),
    "idss": ("IDSS", "ma", ["ma", "a", "ua"]),
    "vp": ("VP", "v", ["v", "mv"]),
    "vt": ("VT", "v", ["v", "mv"]),
    "k": ("K", "ma_per_v2", ["ma_per_v2", "a_per_v2"]),
}

UNIT_LABELS = {
    **CURRENT_LABELS,
    **VOLTAGE_LABELS,
    **RESISTANCE_LABELS,
    **GAIN_LABELS,
}
UNIT_TABLE = {
    **CURRENT_UNITS,
    **VOLTAGE_UNITS,
    **RESISTANCE_UNITS,
    **GAIN_UNITS,
}


def visible_fields(kind: str, method: str) -> list[str]:
    """Only the parameters that exist in the selected circuit are shown."""
    names = ["vdd", "rd"]
    if method in (SELF, DIVIDER):
        names.append("rs")  # fixed and feedback have the source grounded
    if method == FIXED:
        names.append("vgg")
    if method == DIVIDER:
        names += ["r1", "r2"]
    if method in (SELF, FEEDBACK):
        names.append("rg")
    if kind in (JFET, DMOS):
        names += ["idss", "vp"]
    else:
        names += ["vt", "k"]
    # keep a stable, readable order
    order = ["vdd", "rd", "rs", "r1", "r2", "rg", "vgg", "idss", "vp", "vt", "k"]
    return [name for name in order if name in names]


def field_hint(name: str, kind: str, method: str) -> str:
    if name == "vdd":
        return "> 0"
    if name == "rd":
        return "> 0 for feedback" if method == FEEDBACK else ">= 0"
    if name == "rs":
        return "> 0 (self-bias)" if method == SELF else ">= 0"
    if name == "rg":
        return "IG = 0 → no DC effect"
    if name == "r1":
        return "divider top"
    if name == "r2":
        return "divider bottom"
    if name == "vgg":
        return "signed: JFET −2 V, e-MOS +4 V"
    if name == "idss":
        return "> 0"
    if name == "vp":
        return "< 0 (pinch-off)"
    if name == "vt":
        return "threshold, ≥ 0"
    return "A/V²"


def preset_form(case_id: str) -> dict[str, str]:
    case = next(c for c in CASES if c.case_id == case_id)
    spec, device = case.spec, case.device
    form = dict(DEFAULTS)
    form.update(
        {
            "device": device.kind,
            "method": spec.method,
            "vdd": f"{spec.vdd:g}",
            "rd": f"{spec.rd / 1e3:g}",
            "rs": f"{spec.rs / 1e3:g}",
            "rg": f"{spec.rg / 1e6:g}",
            "r1": f"{spec.r1 / 1e3:g}",
            "r2": f"{spec.r2 / 1e3:g}",
            "vgg": f"{spec.vgg:g}",
            "idss": f"{device.idss * 1e3:g}",
            "vp": f"{device.vp:g}",
            "vt": f"{device.vt:g}",
            "k": f"{device.k * 1e3:g}",
            "case": case.case_id,
        }
    )
    return form


def _parse(form: dict[str, str]) -> tuple[FETDevice, BiasSpec, dict[str, str]]:
    merged = {**DEFAULTS, **{k: v for k, v in form.items() if v not in ("", None)}}
    kind = merged["device"]
    method = merged["method"]
    if kind not in KINDS:
        raise ModelError(f"unknown FET family '{kind}'")
    if method not in METHODS:
        raise ModelError(f"unknown bias method '{method}'")

    def num(name: str) -> float:
        label = FIELD_DEFS[name][0]
        raw = (merged.get(name) or "").strip()
        try:
            value = float(raw)
        except ValueError:
            raise ModelError(f"{label}: '{raw}' is not a number") from None
        unit = merged.get(f"{name}_unit", FIELD_DEFS[name][1])
        try:
            return to_si(value, unit, UNIT_TABLE, label)
        except UnitError as exc:
            raise ModelError(str(exc)) from None

    names = visible_fields(kind, method)
    values = {name: num(name) for name in names}

    if kind in (JFET, DMOS):
        device = FETDevice(kind=kind, idss=values["idss"], vp=values["vp"])
    else:
        device = FETDevice(kind=kind, vt=values["vt"], k=values["k"])

    spec = BiasSpec(
        method=method,
        vdd=values["vdd"],
        rd=values["rd"],
        # fixed and drain-feedback bias ground the source: RS is not part of that circuit
        rs=values.get("rs", 0.0) if method in (SELF, DIVIDER) else 0.0,
        rg=values.get("rg", 1e6),
        r1=values.get("r1", 0.0),
        r2=values.get("r2", 0.0),
        vgg=values.get("vgg", 0.0),
    )
    entered = {
        name: f"{merged.get(name, '')} {UNIT_LABELS.get(merged.get(f'{name}_unit', ''), '')}".strip()
        for name in names
    }
    return device, spec, entered


# --------------------------------------------------------------------------
# Formatting helpers
# --------------------------------------------------------------------------
def _f(value: float, unit: str = "", digits: int = 4) -> str:
    text = f"{value:.{digits}g}"
    return f"{text} {unit}".strip()


def _ma(value: float) -> str:
    return f"{value * 1e3:.4g} mA"


def _kv(label: str, value: str) -> str:
    return f"<dt>{label}</dt><dd>{html.escape(value)}</dd>"


# --------------------------------------------------------------------------
# Styling
# --------------------------------------------------------------------------
STYLE = """
:root{--paper:#f1f6f9;--ink:#17344b;--navy:#103658;--teal:#07766e;--tint:#e8f5f1;
--line:#d3e0e9;--muted:#55708a;--ok:#0f7a4d;--warn:#a35b06;--bad:#a3282c}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
font:15px/1.65 "Noto Sans Thai",Tahoma,Arial,sans-serif}
header{background:var(--navy);border-bottom:5px solid #27ac9c;color:#fff;padding:24px 0 20px}
.wrap{max-width:1180px;margin:auto;padding:0 22px}
header .overline{margin:0;font-size:.74rem;letter-spacing:.09em;color:#a9e2dc;font-weight:700}
header h1{margin:6px 0 4px;font-size:1.6rem}
header p{margin:0;color:#d6eef1;font-size:.9rem}
main{padding:22px 0 44px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px 20px;
margin-bottom:16px;box-shadow:0 1px 2px rgba(16,54,88,.05)}
.card h2{margin:0 0 12px;font-size:1.02rem;color:var(--navy)}
.card h3{margin:14px 0 8px;font-size:.92rem;color:var(--navy)}
.cases{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:14px}
.cases-label{font-size:.78rem;color:var(--muted);font-weight:700;letter-spacing:.04em;
text-transform:uppercase;margin-right:4px}
.case-form{display:inline}
.chip{font:inherit;font-size:.78rem;font-weight:700;background:#fff;color:var(--navy);
border:1px solid #b9cdda;border-radius:999px;padding:5px 11px;cursor:pointer}
.chip:hover{background:var(--tint);border-color:var(--teal)}
.chip.active{background:var(--teal);border-color:var(--teal);color:#fff}
.cols{display:grid;grid-template-columns:1.25fr .75fr;gap:16px}
.results{display:grid;grid-template-columns:1.3fr .7fr;gap:16px}
@media(max-width:900px){.cols,.results{grid-template-columns:1fr}}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:12px}
.field{display:flex;flex-direction:column;gap:5px;font-size:.84rem;color:var(--muted)}
.field .input-row{display:flex;gap:6px}
.field input,.field select{font:inherit;color:var(--ink);background:#fbfdfe;
border:1px solid #b9cdda;border-radius:8px;padding:7px 9px;min-width:0;width:100%}
.field input{flex:1}
.field .input-row select{flex:0 0 92px;width:auto}
.field input:focus,.field select:focus{outline:2px solid #8fd3c8;border-color:var(--teal)}
.actions{display:flex;align-items:center;gap:12px;margin-top:16px;flex-wrap:wrap}
button.primary{font:inherit;font-weight:700;background:var(--teal);color:#fff;border:0;
border-radius:9px;padding:11px 22px;cursor:pointer}
button.primary:hover{background:#055f59}
.hint{color:var(--muted);font-size:.82rem;margin:0}
.results img{width:100%;height:auto;display:block;border-radius:8px}
dl.kv{display:grid;grid-template-columns:auto 1fr;gap:7px 14px;margin:0}
dl.kv dt{color:var(--muted);font-size:.85rem;white-space:nowrap}
dl.kv dd{margin:0;font-weight:700;font-variant-numeric:tabular-nums}
.badge{display:inline-block;padding:5px 13px;border-radius:999px;font-size:.8rem;
font-weight:800;letter-spacing:.03em}
.badge.ok{background:#e2f5ea;color:var(--ok)}
.badge.warn{background:#fdf0dd;color:var(--warn)}
.badge.off{background:#eef2f6;color:var(--muted)}
.badge.bad{background:#fdeaea;color:var(--bad)}
.verdict{margin:10px 0 0;font-size:.92rem}
ul.warn{margin:8px 0 0;padding-left:20px}
ul.warn li{margin-bottom:7px;color:var(--warn);font-size:.9rem}
.alert{background:#fdeaea;border:1px solid #efb9bb;color:var(--bad);
border-radius:10px;padding:14px 18px;margin-bottom:16px;font-weight:600}
pre{background:#f6fafc;border:1px solid var(--line);border-radius:8px;padding:13px;
overflow:auto;font-size:.8rem;line-height:1.55;margin:0}
table.res{width:100%;border-collapse:collapse;font-size:.88rem}
table.res th,table.res td{text-align:left;padding:6px 8px;border-bottom:1px solid #e6eef3}
table.res th{color:var(--muted);font-weight:600}
table.res td.num{font-variant-numeric:tabular-nums}
.tag{display:inline-block;font-size:.72rem;font-weight:700;padding:1px 8px;border-radius:999px;
background:#eef2f6;color:var(--muted)}
.tag.ok{background:#e2f5ea;color:var(--ok)}
.tag.bad{background:#fdeaea;color:var(--bad)}
.schematic{background:#fbfdfe;border:1px solid var(--line);border-radius:10px;padding:6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:760px){.two{grid-template-columns:1fr}}
footer{color:var(--muted);font-size:.82rem;padding:0 0 30px}
a{color:var(--teal)}
.sw{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.sw select{font:inherit;border:1px solid #b9cdda;border-radius:8px;padding:7px 9px;background:#fbfdfe}
.sw button{font:inherit;font-weight:700;background:#fff;color:var(--navy);border:1px solid #b9cdda;
border-radius:8px;padding:8px 14px;cursor:pointer}
.sw button:hover{background:var(--tint)}
"""

INLINE_JS = """
document.querySelectorAll('select[data-auto]').forEach(function(s){
  s.addEventListener('change', function(){ if (s.form) s.form.requestSubmit(); });
});
"""


# --------------------------------------------------------------------------
# HTML sections
# --------------------------------------------------------------------------
def _options(units: list[str], selected: str) -> str:
    return "".join(
        f'<option value="{unit}"{" selected" if unit == selected else ""}>'
        f"{html.escape(UNIT_LABELS.get(unit, unit))}</option>"
        for unit in units
    )


def _field(name: str, form: dict[str, str], kind: str, method: str) -> str:
    label, default_unit, units = FIELD_DEFS[name]
    value = html.escape(str(form.get(name, DEFAULTS[name])))
    unit = form.get(f"{name}_unit", default_unit)
    hint = field_hint(name, kind, method)
    return (
        f'<label class="field"><span>{html.escape(label)}'
        f' <em style="font-style:normal;color:#8b6b3f">({html.escape(hint)})</em></span>'
        '<span class="input-row">'
        f'<input name="{name}" value="{value}" inputmode="decimal" required>'
        f'<select name="{name}_unit">{_options(units, unit)}</select>'
        "</span></label>"
    )


def _case_strip(active: str) -> str:
    chips = []
    for case in CASES:
        cls = "chip active" if case.case_id == active else "chip"
        label = f"{case.case_id} · {case.name}"
        chips.append(
            '<form method="post" action="/solve" class="case-form">'
            f'<input type="hidden" name="case" value="{case.case_id}">'
            f'<button type="submit" class="{cls}" title="{html.escape(case.name)}">'
            f"{html.escape(label)}</button></form>"
        )
    return (
        '<div class="cases"><span class="cases-label">Reference cases EE01–EE09</span>'
        + "".join(chips)
        + "</div>"
    )


def _form_card(form: dict[str, str], kind: str, method: str) -> str:
    device_options = "".join(
        f'<option value="{k}"{" selected" if k == kind else ""}>{html.escape(KIND_SHORT[k])}'
        f" — {html.escape({JFET: 'junction FET (IDSS, VP)', DMOS: 'depletion MOSFET (IDSS, VP, VGS may be +)', EMOS: 'enhancement MOSFET (VT, K)'}[k])}"
        "</option>"
        for k in KINDS
    )
    method_options = []
    for m in METHODS:
        required = m in SUPPORTED[kind]
        suffix = "" if required else " · not typical"
        selected = " selected" if m == method else ""
        method_options.append(
            f'<option value="{m}"{selected}>{html.escape(METHOD_LABELS[m])}{suffix}</option>'
        )
    fields = "".join(_field(name, form, kind, method) for name in visible_fields(kind, method))
    return f"""
<section class="card">
  <h2>1 · Device, circuit and parameters</h2>
  <form method="post" action="/solve" id="solve-form">
    <div class="grid" style="margin-bottom:14px">
      <label class="field"><span>FET family</span>
        <select name="device" data-auto>{device_options}</select></label>
      <label class="field"><span>Bias method</span>
        <select name="method" data-auto>{"".join(method_options)}</select></label>
    </div>
    <div class="grid">{fields}</div>
    <div class="actions">
      <button type="submit" class="primary">Analyze Q-point</button>
      <p class="hint">Every value is converted to SI (A, V, Ω, A/V²) before it reaches the equations.
      RG carries no DC current (IG = 0), so it never moves the Q-point.</p>
    </div>
  </form>
</section>
"""


def _schematic_card(kind: str, method: str, point: QPoint) -> str:
    svg = build_svg(kind, method, f"{point.spec.vdd:g} V")
    return f"""
<section class="card">
  <h2>Schematic</h2>
  <div class="schematic">{svg}</div>
  <p class="hint" style="margin-top:8px">
    Device law: <b>{html.escape(point.device.equation())}</b><br>
    Bias relation: <b>{html.escape(point.spec.bias_equation())}</b>
  </p>
</section>
"""


def _status_class(status: str) -> str:
    if status == SATURATION:
        return "ok"
    if status == CUTOFF:
        return "off"
    if status == OHMIC:
        return "warn"
    return "bad"


def _results_card(point: QPoint, plot_uri: str) -> str:
    device, spec = point.device, point.spec
    cls = _status_class(point.status)

    if point.status == SATURATION:
        verdict = (
            f"V<sub>DSQ</sub> = {point.vdsq:.4g} V ≥ V<sub>GSQ</sub> − {device.threshold_name} = "
            f"{point.vds_sat_min:.4g} V → the square-law saturation model is valid for this Q-point."
        )
    elif point.status == OHMIC:
        verdict = (
            f"V<sub>DSQ</sub> = {point.vdsq:.4g} V &lt; V<sub>GSQ</sub> − {device.threshold_name} = "
            f"{point.vds_sat_min:.4g} V → the device is in the ohmic region, so this model "
            "<b>cannot confirm a Q-point</b>."
        )
    elif point.status == CUTOFF:
        verdict = (
            f"V<sub>GSQ</sub> = {point.vgsq:.4g} V does not turn the device on "
            f"({html.escape(device.cutoff_note())}) → I<sub>DQ</sub> = 0 A."
        )
    elif point.status == INVALID:
        verdict = html.escape(point.note or "The model does not cover this bias.")
    else:
        verdict = html.escape(point.note or "No valid operating point.")

    gate_note = ""
    if spec.method == DIVIDER:
        gate_note = (
            f'<p class="hint" style="margin-top:8px">VG = {point.a:.4g} V comes from the divider, '
            f"but the transistor sees VGSQ = {point.vgsq:+.4g} V because VS = {point.vs:.4g} V.</p>"
        )
    elif spec.method == FEEDBACK:
        gate_note = (
            '<p class="hint" style="margin-top:8px">The gate is tied to the drain through RG, '
            f"so VG = VD = {point.vd:.4g} V and VGSQ = VDSQ.</p>"
        )

    return f"""
<section class="results">
  <div class="card">
    <h2>2 · Engineering graphs</h2>
    <img src="{plot_uri}" alt="Transfer characteristic with bias line and DC drain load line with Q-point">
    <p class="hint" style="margin-top:8px">
      <b>A</b> — device transfer characteristic ∩ circuit bias line at (V<sub>GSQ</sub>, I<sub>DQ</sub>).
      <b>B</b> — DC drain load line with the same Q-point at (V<sub>DSQ</sub>, I<sub>DQ</sub>);
      the shaded area is the ohmic region where the model is not valid.
    </p>
  </div>
  <div class="card">
    <h2>3 · Q-point &amp; operating status</h2>
    <p><span class="badge {cls}">{html.escape(STATUS_SHORT[point.status])}</span>
       <span class="hint"> {html.escape(device.label)} · {html.escape(METHOD_LABELS[spec.method])}</span></p>
    <p class="verdict">{verdict}</p>
    <dl class="kv" style="margin-top:12px">
      {_kv("IDQ", _ma(point.idq))}
      {_kv("VGSQ", f"{point.vgsq:+.4f} V")}
      {_kv("VDSQ", f"{point.vdsq:.4f} V")}
      {_kv("VG", f"{point.vg:+.4f} V")}
      {_kv("VS", f"{point.vs:.4f} V")}
      {_kv("VD", f"{point.vd:.4f} V")}
      {_kv(f"VDS(sat,min) = VGSQ − {device.threshold_name}", f"{point.vds_sat_min:.4f} V")}
    </dl>
    {gate_note}
    <p class="hint" style="margin-top:10px">
      All node voltages are measured from the source return (ground = 0 V).<br>
      Residuals: device {point.residual_device:.2e} A · bias line {point.residual_bias:.2e} V.
    </p>
  </div>
</section>
"""


def _steps_card(point: QPoint) -> str:
    steps = "\n".join(point.steps())
    root_rows = []
    for root in point.roots:
        tag = '<span class="tag ok">accepted</span>' if root.accepted else '<span class="tag bad">rejected</span>'
        root_rows.append(
            f"<tr><td class='num'>{root.vgs:+.4f} V</td><td class='num'>{root.id * 1e3:.4f} mA</td>"
            f"<td>{tag}</td><td>{html.escape(root.reason)}</td></tr>"
        )
    roots_html = ""
    if root_rows:
        roots_html = (
            "<h3>Algebraic roots of the intersection (physical root selection)</h3>"
            '<table class="res"><tr><th>VGS</th><th>ID</th><th></th><th>why</th></tr>'
            + "".join(root_rows)
            + "</table>"
        )
    return f"""
<section class="card">
  <h2>4 · How this Q-point was found</h2>
  <pre>{html.escape(steps)}</pre>
  {roots_html}
</section>
"""


def _warnings_card(point: QPoint) -> str:
    if not point.warnings:
        inner = '<p class="hint">No warnings: the operating point is inside every model limit.</p>'
    else:
        items = "".join(f"<li>{html.escape(w)}</li>" for w in point.warnings)
        inner = f'<ul class="warn">{items}</ul>'
    return f"""
<section class="card">
  <h2>5 · Warnings</h2>
  {inner}
</section>
"""


SWEEP_META = {
    "vdd": ("VDD", "V", 1.0, "V"),
    "rd": ("RD", "kΩ", 1e-3, "kohm"),
    "rs": ("RS", "kΩ", 1e-3, "kohm"),
    "vgg": ("VGG", "V", 1.0, "V"),
    "idss": ("IDSS", "mA", 1e3, "ma"),
    "vp": ("VP", "V", 1.0, "V"),
    "vt": ("VT", "V", 1.0, "V"),
    "k": ("K", "mA/V²", 1e3, "ma_per_v2"),
}


def sweep_parameters(point: QPoint) -> list[str]:
    """Parameters worth sweeping for this circuit; the first one is the default.

    Self-bias defaults to RS and fixed bias to VGG because those move IDQ and
    VGSQ most visibly; the others default to VDD.
    """
    if point.spec.method == SELF and point.spec.rs > 0:
        params = ["rs", "vdd", "rd"]
    elif point.spec.method == FIXED:
        params = ["vgg", "vdd", "rd"]
    elif point.spec.rs > 0:
        params = ["vdd", "rd", "rs"]
    else:
        params = ["vdd", "rd"]
    if point.device.is_shockley:
        params += ["idss", "vp"]
    else:
        params += ["vt", "k"]
    return params


def _sensitivity_card(point: QPoint, parameter: str) -> str:
    options = sweep_parameters(point)
    if parameter not in options:
        parameter = options[0]
    device, spec = point.device, point.spec
    base = {
        "vdd": spec.vdd,
        "rd": spec.rd,
        "rs": spec.rs,
        "vgg": spec.vgg,
        "idss": device.idss,
        "vp": device.vp,
        "vt": device.vt,
        "k": device.k,
    }[parameter]
    factors = [0.8, 0.9, 1.0, 1.1, 1.2]
    values = [base * f for f in factors]
    label, unit_text, scale, unit_key = SWEEP_META[parameter]

    rows_html = []
    plot_uri = ""
    try:
        rows = sweep(device, spec, parameter, values)
        scale_values = [value * scale for value, _ in rows]
        with tempfile.TemporaryDirectory() as temp_dir:
            plot_path = Path(temp_dir) / "sweep.png"
            save_sweep_plot(rows=list(zip(scale_values, [r[1] for r in rows])), parameter=label.lower(), path=plot_path, unit=unit_text)
            plot_uri = "data:image/png;base64," + base64.b64encode(plot_path.read_bytes()).decode("ascii")
        for (value, q), shown in zip(rows, scale_values):
            cls = _status_class(q.status)
            mark = " ← current" if abs(value - base) < 1e-12 else ""
            rows_html.append(
                f"<tr><td class='num'>{shown:.4g} {unit_text}{mark}</td>"
                f"<td class='num'>{q.idq * 1e3:.4g}</td>"
                f"<td class='num'>{q.vgsq:+.4g}</td>"
                f"<td class='num'>{q.vdsq:.4g}</td>"
                f"<td><span class='tag {cls}'>{html.escape(STATUS_SHORT[q.status])}</span></td></tr>"
            )
    except (ModelError, ValueError) as exc:
        rows_html.append(f"<tr><td colspan='5'>Cannot sweep {label}: {html.escape(str(exc))}</td></tr>")

    select_html = "".join(
        f'<option value="{p}"{" selected" if p == parameter else ""}>{SWEEP_META[p][0]} ({SWEEP_META[p][1]})</option>'
        for p in options
    )
    plot_block = f'<img src="{plot_uri}" alt="Q-point versus {label}" style="margin-top:12px">' if plot_uri else ""
    return f"""
<section class="card">
  <h2>6 · Parameter study — change one value, watch the Q-point move</h2>
  <form method="post" action="/solve" class="sw">
    {"".join(f'<input type="hidden" name="{k}" value="{html.escape(str(v))}">' for k, v in _hidden_state(point).items())}
    <label class="hint" for="sweep">Sweep</label>
    <select name="sweep" id="sweep">{select_html}</select>
    <button type="submit">Re-analyze ±20 %</button>
    <span class="hint">Values: base × 0.8, 0.9, 1, 1.1, 1.2 · re-solved from the same equations.</span>
  </form>
  <table class="res" style="margin-top:12px">
    <tr><th>{label} ({unit_text})</th><th>IDQ (mA)</th><th>VGSQ (V)</th><th>VDSQ (V)</th><th>status</th></tr>
    {"".join(rows_html)}
  </table>
  {plot_block}
</section>
"""


def _hidden_state(point: QPoint) -> dict[str, str]:
    """Re-build form inputs from the solved point (keeps units as SI-derived display)."""
    device, spec = point.device, point.spec
    return {
        "device": device.kind,
        "method": spec.method,
        "vdd": f"{spec.vdd:g}",
        "vdd_unit": "v",
        "rd": f"{spec.rd / 1e3:g}",
        "rd_unit": "kohm",
        "rs": f"{spec.rs / 1e3:g}",
        "rs_unit": "kohm",
        "rg": f"{spec.rg / 1e6:g}",
        "rg_unit": "mohm",
        "r1": f"{spec.r1 / 1e3:g}",
        "r1_unit": "kohm",
        "r2": f"{spec.r2 / 1e3:g}",
        "r2_unit": "kohm",
        "vgg": f"{spec.vgg:g}",
        "vgg_unit": "v",
        "idss": f"{device.idss * 1e3:g}",
        "idss_unit": "ma",
        "vp": f"{device.vp:g}",
        "vp_unit": "v",
        "vt": f"{device.vt:g}",
        "vt_unit": "v",
        "k": f"{device.k * 1e3:g}",
        "k_unit": "ma_per_v2",
    }


def _page(*, form: dict[str, str], card_form: str, card_schematic: str, body: str, error: str = "", active: str = "") -> str:
    alert = f'<div class="alert">{html.escape(error)}</div>' if error else ""
    return f"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lab 06 — FET Bias &amp; Q-Point Analyzer</title>
<style>{STYLE}</style>
</head>
<body>
<header>
  <div class="wrap">
    <p class="overline">ENG29 2121 · LAB 06 · FET BIAS &amp; Q-POINT ANALYZER</p>
    <h1>Interactive FET Bias &amp; Q-Point Analysis</h1>
    <p>JFET · d-MOSFET · e-MOSFET — fixed, self-bias, voltage-divider and drain-to-gate feedback · N-channel DC</p>
  </div>
</header>
<main class="wrap">
  {_case_strip(active)}
  {alert}
  <div class="cols">
    {card_form}
    <div>{card_schematic}</div>
  </div>
  {body}
</main>
<footer class="wrap">
  Lab 06 · every number, graph and status badge comes from the same solved Q-point.
  <a href="https://github.com/Chanchairkorn-bit/Projectlab5">Projectlab5</a>
</footer>
<script>{INLINE_JS}</script>
</body>
</html>
"""


def _solve_form(form: dict[str, str]) -> tuple[int, str]:
    case_id = (form.get("case") or "").strip()
    active = ""
    if case_id:
        if not any(c.case_id == case_id for c in CASES):
            return 400, _page(
                form=dict(DEFAULTS),
                card_form=_form_card(dict(DEFAULTS), JFET, SELF),
                card_schematic="",
                body="",
                error=f"unknown case '{case_id}'",
            )
        form = preset_form(case_id)
        active = case_id

    merged = {**DEFAULTS, **{k: v for k, v in form.items() if v not in ("", None)}}
    kind = merged["device"]
    method = merged["method"]
    if kind not in KINDS:
        kind = JFET
    if method not in METHODS:
        method = SELF

    try:
        device, spec, _entered = _parse(merged)
    except (ModelError, UnitError) as exc:
        return 400, _page(
            form=merged,
            card_form=_form_card(merged, kind, method),
            card_schematic="",
            body="",
            error=str(exc),
            active=active,
        )

    point = solve_q(device, spec)
    sweep_param = (form.get("sweep") or "").strip()
    options = sweep_parameters(point)
    if sweep_param not in options:
        sweep_param = options[0]

    with tempfile.TemporaryDirectory() as temp_dir:
        plot_path = Path(temp_dir) / "qpoint.png"
        save_qpoint_plot(point=point, path=plot_path)
        plot_uri = "data:image/png;base64," + base64.b64encode(plot_path.read_bytes()).decode("ascii")

    body = (
        _results_card(point, plot_uri)
        + _steps_card(point)
        + _warnings_card(point)
        + _sensitivity_card(point, sweep_param)
    )
    page = _page(
        form=merged,
        card_form=_form_card(merged, kind, method),
        card_schematic=_schematic_card(kind, method, point),
        body=body,
        active=active,
    )
    return 200, page


# --------------------------------------------------------------------------
# HTTP server
# --------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "Projectlab6/1.0"
    protocol_version = "HTTP/1.1"

    def _send(self, status: int, body: str, content_type: str = "text/html; charset=utf-8") -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            status, page = _solve_form(preset_form("EE02"))
            self._send(status, page)
        elif path == "/health":
            self._send(200, "ok", "text/plain; charset=utf-8")
        else:
            self._send(404, "not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/solve":
            self._send(404, "not found", "text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(max(0, min(length, 64 * 1024))).decode("utf-8", "replace")
        form = {key: values[0] for key, values in parse_qs(raw, keep_blank_values=True).items()}
        status, page = _solve_form(form)
        self._send(status, page)

    def handle(self) -> None:  # keep-alive resets from closing tabs out of the log
        try:
            super().handle()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass

    def log_message(self, fmt_string: str, *args) -> None:
        print(f"[fetweb] {self.address_string()} {fmt_string % args}")


def serve(host: str = "127.0.0.1", port: int = 8001) -> int:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Lab 06 FET Bias & Q-Point Analyzer: http://{host}:{port}/   (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
    return 0
