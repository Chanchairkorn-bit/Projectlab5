"""Command-line interface for Projectlab5 - JFET Analyzer.

    py run.py bias      --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
    py run.py transfer  --vgs -2 --idss 8 --vp -4
    py run.py selftest

Values that share a unit are entered with an explicit unit flag, for
example ``--rd 2 --rd-unit kohm``.  Everything is converted to SI before
it reaches the model, so mA with ohm can never be mixed by accident.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .bias import solve
from .cases import run_all
from .jfet_model import JFET, ModelError
from .plot import save_transfer_plot
from .report import build_report, write_transfer_csv
from .units import (
    CURRENT_UNITS,
    RESISTANCE_UNITS,
    VOLTAGE_UNITS,
    UnitError,
    to_si,
)

CURRENT_CHOICES = ["a", "ma", "ua"]
VOLTAGE_CHOICES = ["v", "mv"]
RESISTANCE_CHOICES = ["ohm", "kohm", "mohm"]

CURRENT_LABEL_TEXT = {"a": "A", "ma": "mA", "ua": "uA"}
VOLTAGE_LABEL_TEXT = {"v": "V", "mv": "mV"}
RESISTANCE_LABEL_TEXT = {"ohm": "ohm", "kohm": "kohm", "mohm": "mohm"}


def _force_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):  # pragma: no cover - console quirks
                pass


def _add_device_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("JFET device (DC parameters)")
    group.add_argument("--idss", type=float, default=8.0, help="IDSS value (default: 8)")
    group.add_argument(
        "--idss-unit", choices=CURRENT_CHOICES, default="ma", help="IDSS unit (default: ma)"
    )
    group.add_argument(
        "--vp", type=float, default=-4.0, help="pinch-off voltage VP, must be < 0 (default: -4)"
    )
    group.add_argument(
        "--vp-unit", choices=VOLTAGE_CHOICES, default="v", help="VP unit (default: v)"
    )


def _add_output_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("display and output")
    group.add_argument(
        "--unit-current", choices=CURRENT_CHOICES, default="ma", help="current display unit"
    )
    group.add_argument(
        "--unit-voltage", choices=VOLTAGE_CHOICES, default="v", help="voltage display unit"
    )
    group.add_argument(
        "--unit-resistance",
        choices=RESISTANCE_CHOICES,
        default="kohm",
        help="resistance display unit",
    )
    group.add_argument("--points", type=int, default=201, help="transfer table points (default: 201)")
    group.add_argument("--outdir", default="outputs", help="output folder (default: outputs)")
    group.add_argument("--no-plot", action="store_true", help="skip the PNG plot")
    group.add_argument("--no-csv", action="store_true", help="skip the CSV table")


def _entered(value: float, unit: str, labels: dict[str, str]) -> str:
    return f"{value:g} {labels[unit]}"


def _device(args: argparse.Namespace) -> JFET:
    return JFET(
        idss=to_si(args.idss, args.idss_unit, CURRENT_UNITS, "IDSS"),
        vp=to_si(args.vp, args.vp_unit, VOLTAGE_UNITS, "VP"),
    )


def _write_outputs(
    *,
    args: argparse.Namespace,
    jfet: JFET,
    result=None,
    transfer_vgs: float | None = None,
    vgg: float = 0.0,
    rs: float = 0.0,
    inputs: dict[str, float],
    entered: dict[str, str],
) -> int:
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    png_path = outdir / "transfer_curve.png"
    csv_path = outdir / "transfer_curve.csv"
    txt_path = outdir / "report.txt"

    files: list[Path] = []
    if not args.no_plot:
        files.append(png_path)
    if not args.no_csv:
        files.append(csv_path)
    files.append(txt_path)

    report = build_report(
        jfet=jfet,
        inputs=inputs,
        entered=entered,
        result=result,
        transfer_vgs=transfer_vgs,
        files=files,
        unit_current=args.unit_current,
        unit_voltage=args.unit_voltage,
        unit_resistance=args.unit_resistance,
        points=args.points,
    )

    print(report)
    txt_path.write_text(report, encoding="utf-8")

    rows = jfet.transfer_table(args.points)
    if not args.no_csv:
        write_transfer_csv(rows, csv_path)
    if not args.no_plot:
        save_transfer_plot(
            jfet=jfet,
            path=png_path,
            result=result,
            vgg=vgg,
            rs=rs,
            points=args.points,
        )
    return 0


def _cmd_bias(args: argparse.Namespace) -> int:
    jfet = _device(args)
    vdd = to_si(args.vdd, args.vdd_unit, VOLTAGE_UNITS, "VDD")
    rd = to_si(args.rd, args.rd_unit, RESISTANCE_UNITS, "RD")
    rs = to_si(args.rs, args.rs_unit, RESISTANCE_UNITS, "RS")
    rg = to_si(args.rg, args.rg_unit, RESISTANCE_UNITS, "RG")
    vgg = to_si(args.vgg, args.vgg_unit, VOLTAGE_UNITS, "VGG")

    result = solve(jfet, vdd, rd, rs, vgg)

    transfer_vgs = None
    if args.vgs is not None:
        transfer_vgs = to_si(args.vgs, args.vgs_unit, VOLTAGE_UNITS, "VGS")
        jfet.id_at(transfer_vgs)  # raises ModelError when VGS > 0 V

    inputs = {
        "vdd": vdd,
        "rd": rd,
        "rs": rs,
        "rg": rg,
        "vgg": vgg,
    }
    entered = {
        "idss": _entered(args.idss, args.idss_unit, CURRENT_LABEL_TEXT),
        "vp": _entered(args.vp, args.vp_unit, VOLTAGE_LABEL_TEXT),
        "vdd": _entered(args.vdd, args.vdd_unit, VOLTAGE_LABEL_TEXT),
        "rd": _entered(args.rd, args.rd_unit, RESISTANCE_LABEL_TEXT),
        "rs": _entered(args.rs, args.rs_unit, RESISTANCE_LABEL_TEXT),
        "rg": _entered(args.rg, args.rg_unit, RESISTANCE_LABEL_TEXT),
        "vgg": _entered(args.vgg, args.vgg_unit, VOLTAGE_LABEL_TEXT),
    }
    return _write_outputs(
        args=args,
        jfet=jfet,
        result=result,
        transfer_vgs=transfer_vgs,
        vgg=vgg,
        rs=rs,
        inputs=inputs,
        entered=entered,
    )


def _cmd_transfer(args: argparse.Namespace) -> int:
    jfet = _device(args)
    if args.points < 2:
        raise ValueError("--points must be >= 2")

    transfer_vgs = None
    if args.vgs is not None:
        transfer_vgs = to_si(args.vgs, args.vgs_unit, VOLTAGE_UNITS, "VGS")
        jfet.id_at(transfer_vgs)  # raises ModelError when VGS > 0 V

    entered = {
        "idss": _entered(args.idss, args.idss_unit, CURRENT_LABEL_TEXT),
        "vp": _entered(args.vp, args.vp_unit, VOLTAGE_LABEL_TEXT),
    }
    return _write_outputs(
        args=args,
        jfet=jfet,
        result=None,
        transfer_vgs=transfer_vgs,
        inputs={},
        entered=entered,
    )


def _cmd_web(args: argparse.Namespace) -> int:
    from .web import serve

    return serve(host=args.host, port=args.port)


def _cmd_selftest(args: argparse.Namespace) -> int:
    cases = run_all()
    print("=" * 82)
    print(" Lab 05 validation cases  (expected = hand calculation, observed = this program)")
    print("=" * 82)
    for case in cases:
        print()
        print(f"[{case.case_id}] {case.name}")
        print(f"  given    : {case.given}")
        print(f"  expected : {case.expected}")
        print(f"  observed : {case.observed}")
        print(f"  result   : {'PASS' if case.passed else 'FAIL'}")
    passed = sum(1 for case in cases if case.passed)
    print()
    print("-" * 82)
    print(f" {passed}/{len(cases)} cases PASS")
    return 0 if passed == len(cases) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run.py",
        description=(
            "N-channel JFET DC analyzer: Shockley transfer characteristic and "
            "self-bias / fixed gate-bias Q-point (ENG29 2121 Lab 05)."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"Projectlab5 {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    bias = subparsers.add_parser(
        "bias",
        help="solve the DC Q-point, region check and residuals",
        description="Solve the DC operating point and verify the region of operation.",
    )
    _add_device_args(bias)
    circuit = bias.add_argument_group("circuit")
    circuit.add_argument("--vdd", type=float, default=15.0, help="drain supply VDD")
    circuit.add_argument("--vdd-unit", choices=VOLTAGE_CHOICES, default="v")
    circuit.add_argument("--rd", type=float, default=2.0, help="drain resistor RD")
    circuit.add_argument("--rd-unit", choices=RESISTANCE_CHOICES, default="kohm")
    circuit.add_argument("--rs", type=float, default=1.0, help="source resistor RS")
    circuit.add_argument("--rs-unit", choices=RESISTANCE_CHOICES, default="kohm")
    circuit.add_argument("--rg", type=float, default=1.0, help="gate resistor RG (no DC effect)")
    circuit.add_argument("--rg-unit", choices=RESISTANCE_CHOICES, default="mohm")
    circuit.add_argument(
        "--vgg", type=float, default=0.0, help="gate battery VGG (0 = pure self-bias)"
    )
    circuit.add_argument("--vgg-unit", choices=VOLTAGE_CHOICES, default="v")
    circuit.add_argument(
        "--vgs", type=float, default=None, help="optional extra transfer check at this VGS"
    )
    circuit.add_argument("--vgs-unit", choices=VOLTAGE_CHOICES, default="v")
    _add_output_args(bias)
    bias.set_defaults(func=_cmd_bias)

    transfer = subparsers.add_parser(
        "transfer",
        help="evaluate the Shockley transfer curve",
        description="Evaluate ID(VGS) and export the transfer table and plot.",
    )
    _add_device_args(transfer)
    transfer.add_argument(
        "--vgs", type=float, default=None, help="optional single VGS to check (e.g. 0, -2 or VP)"
    )
    transfer.add_argument("--vgs-unit", choices=VOLTAGE_CHOICES, default="v")
    _add_output_args(transfer)
    transfer.set_defaults(func=_cmd_transfer)

    selftest = subparsers.add_parser(
        "selftest",
        help="run the J1-J7 validation cases against hand calculations",
        description="Run the J1-J7 validation cases and print PASS/FAIL.",
    )
    selftest.set_defaults(func=_cmd_selftest)

    web = subparsers.add_parser(
        "web",
        help="(optional) serve the same engine as a local web page",
        description=(
            "Start a local web UI for the same engine. Uses the standard library "
            "http.server, so no extra dependency is needed. The graded deliverable "
            "remains the CLI."
        ),
    )
    web.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1)")
    web.add_argument("--port", type=int, default=8000, help="TCP port (default: 8000)")
    web.set_defaults(func=_cmd_web)

    return parser


def main(argv: list[str] | None = None) -> int:
    _force_utf8()
    arguments = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    if not arguments:
        arguments = ["bias"]
    args = parser.parse_args(arguments)
    try:
        return args.func(args)
    except (ModelError, UnitError, ValueError) as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        return 2
