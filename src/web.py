"""Optional local web UI for the JFET analyzer (standard library only).

This is a convenience preview of the same CLI engine: no Flask, no extra
dependency, no JavaScript.  It renders the form, solves the Q-point with
``bias.solve`` and shows the same plot/report that the CLI writes.

    py run.py web --port 8000      ->  http://127.0.0.1:8000/

The Lab 05 requirement is the CLI; this module is an optional extra.
"""

from __future__ import annotations

import base64
import html
import io
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .bias import REGION_LABELS, SATURATION, BiasResult, solve
from .jfet_model import JFET, ModelError
from .plot import save_transfer_plot
from .report import build_report
from .units import (
    CURRENT_LABELS,
    CURRENT_UNITS,
    RESISTANCE_LABELS,
    RESISTANCE_UNITS,
    VOLTAGE_LABELS,
    VOLTAGE_UNITS,
    UnitError,
    fmt,
    fmt_sci,
    to_si,
)

DEFAULTS = {
    "idss": "8",
    "idss_unit": "ma",
    "vp": "-4",
    "vp_unit": "v",
    "vdd": "15",
    "vdd_unit": "v",
    "rd": "2",
    "rd_unit": "kohm",
    "rs": "1",
    "rs_unit": "kohm",
    "rg": "1",
    "rg_unit": "mohm",
    "vgg": "0",
    "vgg_unit": "v",
}

UNIT_CHOICES = {
    "idss": ["ma", "a", "ua"],
    "vp": ["v", "mv"],
    "vdd": ["v", "mv"],
    "rd": ["kohm", "ohm", "mohm"],
    "rs": ["kohm", "ohm", "mohm"],
    "rg": ["mohm", "kohm", "ohm"],
    "vgg": ["v", "mv"],
}

UNIT_LABELS = {**CURRENT_LABELS, **VOLTAGE_LABELS, **RESISTANCE_LABELS}

STYLE = """
:root{--paper:#f1f6f9;--ink:#17344b;--navy:#103658;--teal:#07766e;--tint:#e8f5f1;
--line:#d3e0e9;--muted:#55708a;--ok:#0f7a4d;--warn:#a35b06;--bad:#a3282c}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
font:15px/1.65 "Noto Sans Thai",Tahoma,Arial,sans-serif}
header{background:var(--navy);border-bottom:5px solid #27ac9c;color:#fff;padding:26px 0 22px}
.wrap{max-width:1060px;margin:auto;padding:0 22px}
header .overline{margin:0;font-size:.74rem;letter-spacing:.09em;color:#a9e2dc;font-weight:700}
header h1{margin:6px 0 4px;font-size:1.7rem}
header p{margin:0;color:#d6eef1;font-size:.9rem}
main{padding:26px 0 44px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:20px 22px;
margin-bottom:18px;box-shadow:0 1px 2px rgba(16,54,88,.05)}
.card h2{margin:0 0 14px;font-size:1.05rem;color:var(--navy)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px}
.field{display:flex;flex-direction:column;gap:5px;font-size:.86rem;color:var(--muted)}
.field .input-row{display:flex;gap:6px}
.field input,.field select{font:inherit;color:var(--ink);background:#fbfdfe;
border:1px solid #b9cdda;border-radius:8px;padding:8px 10px;min-width:0}
.field input{flex:1}
.field select{flex:0 0 86px}
.field input:focus,.field select:focus{outline:2px solid #8fd3c8;border-color:var(--teal)}
.actions{display:flex;align-items:center;gap:12px;margin-top:18px;flex-wrap:wrap}
button{font:inherit;font-weight:700;background:var(--teal);color:#fff;border:0;
border-radius:9px;padding:11px 22px;cursor:pointer}
button:hover{background:#055f59}
.hint{color:var(--muted);font-size:.82rem;margin:0}
.results{display:grid;grid-template-columns:1.15fr .85fr;gap:18px}
@media(max-width:860px){.results{grid-template-columns:1fr}}
.results img{width:100%;height:auto;display:block;border-radius:8px}
dl.kv{display:grid;grid-template-columns:auto 1fr;gap:9px 16px;margin:0}
dl.kv dt{color:var(--muted);font-size:.86rem;white-space:nowrap}
dl.kv dd{margin:0;font-weight:700;font-variant-numeric:tabular-nums}
.badge{display:inline-block;padding:4px 12px;border-radius:999px;font-size:.8rem;
font-weight:800;letter-spacing:.03em}
.badge.ok{background:#e2f5ea;color:var(--ok)}
.badge.bad{background:#fdeaea;color:var(--bad)}
.badge.off{background:#eef2f6;color:var(--muted)}
.check{margin:12px 0 0;font-size:.9rem}
.check b{color:var(--navy)}
ul.warn{margin:10px 0 0;padding-left:22px}
ul.warn li{margin-bottom:8px;color:var(--warn)}
.alert{background:#fdeaea;border:1px solid #efb9bb;color:var(--bad);
border-radius:10px;padding:14px 18px;margin-bottom:18px;font-weight:600}
table.res{width:100%;border-collapse:collapse;font-size:.9rem}
table.res th,table.res td{text-align:left;padding:7px 8px;border-bottom:1px solid #e6eef3}
table.res th{color:var(--muted);font-weight:600}
details{margin-top:14px}
summary{cursor:pointer;font-weight:700;color:var(--navy);font-size:.92rem}
pre{background:#f6fafc;border:1px solid var(--line);border-radius:8px;padding:14px;
overflow:auto;font-size:.8rem;line-height:1.5}
footer{color:var(--muted);font-size:.82rem;padding:0 0 30px}
a{color:var(--teal)}
"""


def _options(units: list[str], selected: str) -> str:
    return "".join(
        f'<option value="{unit}"{" selected" if unit == selected else ""}>'
        f"{html.escape(UNIT_LABELS.get(unit, unit))}</option>"
        for unit in units
    )


def _field(name: str, label: str, form: dict[str, str], hint: str = "") -> str:
    value = html.escape(form.get(name, DEFAULTS[name]))
    unit = form.get(f"{name}_unit", DEFAULTS[f"{name}_unit"])
    return (
        f'<label class="field"><span>{html.escape(label)}'
        + (f' <em style="font-style:normal;color:#8b6b3f">({html.escape(hint)})</em>' if hint else "")
        + "</span>"
        '<span class="input-row">'
        f'<input name="{name}" value="{value}" inputmode="decimal" required>'
        f'<select name="{name}_unit">{_options(UNIT_CHOICES[name], unit)}</select>'
        "</span></label>"
    )


def _form(form: dict[str, str]) -> str:
    return f"""
<section class="card">
  <h2>1 · Parameters</h2>
  <form method="post" action="/solve">
    <div class="grid">
      {_field("idss", "IDSS", form, "> 0")}
      {_field("vp", "VP", form, "< 0")}
      {_field("vdd", "VDD", form, "> 0")}
      {_field("rd", "RD", form, ">= 0")}
      {_field("rs", "RS", form, "0 = fixed bias")}
      {_field("rg", "RG", form, "no DC effect")}
      {_field("vgg", "VGS", form, "-2 V, 0 = self-bias")}
    </div>
    <div class="actions">
      <button type="submit">Analyze Q-point</button>
      <p class="hint">All values are converted to SI (A, V, &Omega;) before calculation.</p>
    </div>
  </form>
</section>
"""


def _badge(region: str) -> str:
    if region == SATURATION:
        return f'<span class="badge ok">{REGION_LABELS[region]}</span>'
    if region == "cutoff":
        return f'<span class="badge off">{REGION_LABELS[region]}</span>'
    return f'<span class="badge bad">{REGION_LABELS[region]}</span>'


def _results(
    jfet: JFET,
    result: BiasResult,
    *,
    plot_uri: str,
    csv_uri: str,
    report: str,
) -> str:
    def cur(value: float) -> str:
        return fmt(value, "ma", CURRENT_UNITS, CURRENT_LABELS)

    def vol(value: float) -> str:
        return fmt(value, "v", VOLTAGE_UNITS, VOLTAGE_LABELS)

    region_class = "" if result.region == SATURATION else "bad"
    check = (
        f"V<sub>DS</sub> = {result.vdsq:.4g} V "
        f"{'&ge;' if result.region == SATURATION else '&lt;'} "
        f"V<sub>DS(sat,min)</sub> = {result.vds_sat_min:.4g} V"
    )
    if result.region == SATURATION:
        verdict = "Shockley model applicable for this Q-point."
    elif result.region == "ohmic":
        verdict = (
            "Model not applicable (ohmic/triode) &mdash; do not treat I<sub>DQ</sub> as a valid Q-point."
        )
    else:
        verdict = "Channel is cut off, I<sub>DQ</sub> = 0 A."

    warnings = ""
    if result.warnings:
        items = "".join(f"<li>{html.escape(w)}</li>" for w in result.warnings)
        warnings = f"""
<section class="card">
  <h2>4 · Warnings</h2>
  <ul class="warn">{items}</ul>
</section>"""

    return f"""
<section class="results">
  <div class="card">
    <h2>2 · Transfer characteristic &amp; Q-point</h2>
    <img src="{plot_uri}" alt="JFET transfer characteristic with Q-point">
  </div>
  <div class="card">
    <h2>3 · Q-point</h2>
    <dl class="kv">
      <dt>V<sub>GSQ</sub></dt><dd>{vol(result.vgsq)}</dd>
      <dt>I<sub>DQ</sub></dt><dd>{cur(result.idq)}</dd>
      <dt>V<sub>DSQ</sub></dt><dd>{vol(result.vdsq)}</dd>
      <dt>V<sub>D</sub></dt><dd>{vol(result.vd)}</dd>
      <dt>V<sub>S</sub></dt><dd>{vol(result.vs)}</dd>
      <dt>V<sub>DS(sat,min)</sub></dt><dd>{vol(result.vds_sat_min)}</dd>
      <dt>Region</dt><dd>{_badge(result.region)}</dd>
    </dl>
    <p class="check"><b>Check:</b> {check}</p>
    <p class="check">{html.escape(verdict)}</p>
    <details>
      <summary>Residuals &amp; solver</summary>
      <dl class="kv" style="margin-top:10px">
        <dt>r<sub>1</sub></dt><dd>{fmt_sci(result.residual_shockley, "A")}</dd>
        <dt>r<sub>2</sub></dt><dd>{fmt_sci(result.residual_bias, "V")}</dd>
        <dt>iterations</dt><dd>{result.iterations}</dd>
        <dt>bracket</dt><dd>{result.bracket_width:.2e} A</dd>
        <dt>IDSS</dt><dd>{cur(jfet.idss)}</dd>
        <dt>VP</dt><dd>{vol(jfet.vp)}</dd>
      </dl>
    </details>
    <p class="hint" style="margin-top:12px">
      <a href="{csv_uri}" download="transfer_curve.csv">Download transfer table (CSV)</a>
    </p>
  </div>
</section>{warnings}
<section class="card">
  <h2>5 · Model limitations</h2>
  <ul class="hint" style="line-height:1.7">
    <li>Valid only for V<sub>P</sub> &le; V<sub>GS</sub> &le; 0 V and V<sub>DS</sub> &ge; V<sub>GS</sub> &minus; V<sub>P</sub>.</li>
    <li>V<sub>GS</sub> &le; V<sub>P</sub> &rarr; cutoff; V<sub>GS</sub> &gt; 0 V is outside this model.</li>
    <li>No &lambda;, I<sub>GSS</sub>, breakdown or junction capacitances.</li>
    <li>IDSS/VP vary between devices; temperature drift is ignored.</li>
    <li>R<sub>G</sub> carries no DC current and does not move the Q-point.</li>
  </ul>
  <details>
    <summary>Full text report (same as <code>outputs/report.txt</code>)</summary>
    <pre>{html.escape(report)}</pre>
  </details>
</section>
"""


def _page(form: dict[str, str], body: str = "", error: str = "") -> str:
    alert = f'<div class="alert">{html.escape(error)}</div>' if error else ""
    return f"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Projectlab5 — JFET Analyzer</title>
<style>{STYLE}</style>
</head>
<body>
<header>
  <div class="wrap">
    <p class="overline">ENG29 2121 · LAB 05 · INDIVIDUAL PROJECT</p>
    <h1>Projectlab5 — JFET Analyzer</h1>
    <p>N-channel JFET · Shockley transfer characteristic · self-bias &amp; fixed gate bias Q-point</p>
  </div>
</header>
<main class="wrap">
  {alert}
  {_form(form)}
  {body}
</main>
<footer class="wrap">
  Local preview only · the graded deliverable is the CLI (<code>py run.py</code>).
  <a href="https://github.com/Chanchairkorn-bit/Projectlab5">Projectlab5</a>
</footer>
</body>
</html>
"""


def _parse_float(form: dict[str, str], name: str, label: str) -> float:
    raw = (form.get(name) or "").strip()
    if not raw:
        raise ModelError(f"{label}: please enter a value")
    try:
        return float(raw)
    except ValueError:
        raise ModelError(f"{label}: '{raw}' is not a number") from None


def _solve_form(form: dict[str, str]) -> tuple[int, str]:
    merged = {**DEFAULTS, **{k: v for k, v in form.items() if v != ""}}
    try:
        idss = to_si(_parse_float(merged, "idss", "IDSS"), merged["idss_unit"], CURRENT_UNITS, "IDSS")
        vp = to_si(_parse_float(merged, "vp", "VP"), merged["vp_unit"], VOLTAGE_UNITS, "VP")
        vdd = to_si(_parse_float(merged, "vdd", "VDD"), merged["vdd_unit"], VOLTAGE_UNITS, "VDD")
        rd = to_si(_parse_float(merged, "rd", "RD"), merged["rd_unit"], RESISTANCE_UNITS, "RD")
        rs = to_si(_parse_float(merged, "rs", "RS"), merged["rs_unit"], RESISTANCE_UNITS, "RS")
        rg = to_si(_parse_float(merged, "rg", "RG"), merged["rg_unit"], RESISTANCE_UNITS, "RG")
        vgs_bias = to_si(_parse_float(merged, "vgg", "VGS"), merged["vgg_unit"], VOLTAGE_UNITS, "VGS")
        # The form field is labelled VGS (negative in the textbook circuit); the
        # solver takes the gate-battery magnitude VGG, so either sign is accepted.
        vgg = abs(vgs_bias)

        jfet = JFET(idss=idss, vp=vp)
        result = solve(jfet, vdd, rd, rs, vgg)
        if vgg > 0.0 and rs > 0.0:
            result.warnings.append(
                f"W7  RS > 0 ohm: the VGS field acts as the gate bias VGG = {vgg:g} V, so the "
                f"actual operating point is VGS = {result.vgsq:.4g} V "
                "(VGS = -VGG - ID*RS is solved, not entered)."
            )
    except (ModelError, UnitError) as exc:
        return 400, _page(merged, error=str(exc))

    entered = {
        "idss": f"{merged['idss']} {UNIT_LABELS[merged['idss_unit']]}",
        "vp": f"{merged['vp']} {UNIT_LABELS[merged['vp_unit']]}",
        "vdd": f"{merged['vdd']} {UNIT_LABELS[merged['vdd_unit']]}",
        "rd": f"{merged['rd']} {UNIT_LABELS[merged['rd_unit']]}",
        "rs": f"{merged['rs']} {UNIT_LABELS[merged['rs_unit']]}",
        "rg": f"{merged['rg']} {UNIT_LABELS[merged['rg_unit']]}",
        "vgg": f"{merged['vgg']} {UNIT_LABELS[merged['vgg_unit']]}",
    }
    report = build_report(
        jfet=jfet,
        inputs={"vdd": vdd, "rd": rd, "rs": rs, "rg": rg, "vgg": vgg},
        entered=entered,
        result=result,
        unit_current="ma",
        unit_voltage="v",
        unit_resistance="kohm",
        points=201,
    )

    rows = jfet.transfer_table(201)
    buffer = io.StringIO()
    buffer.write("vgs_v,id_a,id_ma\n")
    for vgs, current in rows:
        buffer.write(f"{vgs:.6f},{current:.9e},{current * 1e3:.6f}\n")
    csv_uri = "data:text/csv;charset=utf-8;base64," + base64.b64encode(
        buffer.getvalue().encode("utf-8")
    ).decode("ascii")

    with tempfile.TemporaryDirectory() as temp_dir:
        plot_path = Path(temp_dir) / "transfer_curve.png"
        save_transfer_plot(jfet=jfet, path=plot_path, result=result, vgg=vgg, rs=rs, points=201)
        plot_uri = "data:image/png;base64," + base64.b64encode(plot_path.read_bytes()).decode("ascii")

    body = _results(jfet, result, plot_uri=plot_uri, csv_uri=csv_uri, report=report)
    return 200, _page(merged, body=body)


class Handler(BaseHTTPRequestHandler):
    server_version = "Projectlab5/1.0"
    protocol_version = "HTTP/1.1"

    def _send(self, status: int, body: str, content_type: str) -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, _page(dict(DEFAULTS)), "text/html; charset=utf-8")
        elif path == "/health":
            self._send(200, "ok", "text/plain; charset=utf-8")
        else:
            self._send(404, "not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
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
        self._send(status, page, "text/html; charset=utf-8")

    def log_message(self, fmt_string: str, *args) -> None:  # keep the console tidy
        print(f"[web] {self.address_string()} {fmt_string % args}")


def serve(host: str = "127.0.0.1", port: int = 8000) -> int:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"JFET Analyzer web UI: http://{host}:{port}/   (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
    return 0
