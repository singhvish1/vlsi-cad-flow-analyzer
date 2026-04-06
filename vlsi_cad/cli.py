from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import platform
import subprocess
import sys
import time
from pathlib import Path

from .analysis import run_analysis
from .drc import run_drc
from .parser import parse_netlist
from .placement import place_gates
from .reporting import build_report_dict, write_reports
from .routing import route_design
from .storage import compare_runs, list_runs, save_run
from .visualize import plot_circuit_graph, plot_placement_layout


def configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def cmd_load_design(args: argparse.Namespace) -> None:
    design = parse_netlist(args.netlist)
    payload = design.to_dict()

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Design loaded and written to: {out}")
    else:
        print(json.dumps(payload, indent=2))


def cmd_run_analysis(args: argparse.Namespace) -> None:
    design = parse_netlist(args.netlist)
    analysis = run_analysis(design)

    print(f"Critical path delay: {analysis.critical_path_delay:.3f}")
    print(f"Critical path: {' -> '.join(analysis.critical_path)}")

    if args.plot_graph:
        plot_circuit_graph(design, args.plot_graph)
        print(f"Circuit graph saved to: {args.plot_graph}")


def cmd_run_placement(args: argparse.Namespace) -> None:
    design = parse_netlist(args.netlist)
    placement = place_gates(design, iterations=args.iterations)
    routing = route_design(design, placement)

    print(f"Placement grid: {placement.width} x {placement.height}")
    print(f"Total wire length: {routing.total_wire_length}")

    if args.plot_layout:
        plot_placement_layout(design, placement, args.plot_layout)
        print(f"Placement layout saved to: {args.plot_layout}")


def cmd_generate_report(args: argparse.Namespace) -> None:
    stage_times: dict[str, float] = {}

    t0 = time.perf_counter()
    design = parse_netlist(args.netlist)
    stage_times["parse_netlist"] = time.perf_counter() - t0

    t1 = time.perf_counter()
    analysis = run_analysis(design)
    stage_times["analysis"] = time.perf_counter() - t1

    t2 = time.perf_counter()
    placement = place_gates(design, iterations=args.iterations)
    stage_times["placement"] = time.perf_counter() - t2

    t3 = time.perf_counter()
    routing = route_design(design, placement)
    stage_times["routing"] = time.perf_counter() - t3

    t4 = time.perf_counter()
    drc = run_drc(
        analysis=analysis,
        placement=placement,
        fanout_limit=args.fanout_limit,
        max_delay=args.max_delay,
    )
    stage_times["drc"] = time.perf_counter() - t4

    metadata = {
        "generated_at": dt.datetime.now(dt.UTC).isoformat(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "netlist": str(Path(args.netlist).resolve()),
    }

    t5 = time.perf_counter()
    report = build_report_dict(
        design,
        analysis,
        placement,
        routing,
        drc,
        metadata=metadata,
        stage_times=stage_times,
    )
    files = write_reports(report, args.output_prefix)
    stage_times["write_reports"] = time.perf_counter() - t5

    if args.plot_graph:
        plot_circuit_graph(design, args.plot_graph)
    if args.plot_layout:
        plot_placement_layout(design, placement, args.plot_layout)

    print("Reports generated:")
    print(f" - JSON: {files['json']}")
    print(f" - Text: {files['text']}")

    run_id = save_run(
        args.db_path,
        {
            "created_at": metadata["generated_at"],
            "design_name": design.name,
            "netlist_path": metadata["netlist"],
            "critical_delay": analysis.critical_path_delay,
            "total_wire_length": routing.total_wire_length,
            "area_estimate": report["area_estimate"],
            "drc_clean": drc.is_clean,
            "violation_count": len(drc.violations),
            "report_json_path": str(Path(files["json"]).resolve()),
            "report_txt_path": str(Path(files["text"]).resolve()),
            "metadata": {
                "stage_times_seconds": stage_times,
                "max_delay": args.max_delay,
                "fanout_limit": args.fanout_limit,
            },
        },
    )
    print(f" - Run ID: {run_id} (database: {args.db_path})")


def cmd_list_runs(args: argparse.Namespace) -> None:
    rows = list_runs(args.db_path, limit=args.limit)
    if not rows:
        print("No runs found.")
        return

    print("Recent runs:")
    for row in rows:
        print(
            " - "
            f"id={row['id']} design={row['design_name']} "
            f"delay={row['critical_delay']:.3f} "
            f"wire={row['total_wire_length']} "
            f"violations={row['violation_count']} "
            f"created_at={row['created_at']}"
        )


def cmd_compare_runs(args: argparse.Namespace) -> None:
    comparison = compare_runs(args.db_path, args.run_a, args.run_b)
    delta = comparison["delta"]

    print(f"Comparing runs {args.run_a} -> {args.run_b}")
    print(f" - Critical delay delta: {delta['critical_delay']:+.3f}")
    print(f" - Wire length delta: {delta['total_wire_length']:+d}")
    print(f" - Area delta: {delta['area_estimate']:+.3f}")
    print(f" - Violation count delta: {delta['violation_count']:+d}")


def cmd_perl_stats(args: argparse.Namespace) -> None:
    script_path = Path(__file__).resolve().parent.parent / "tools" / "netlist_stats.pl"
    result = subprocess.run(
        ["perl", str(script_path), args.netlist],
        check=False,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Perl stats command failed")

    print(result.stdout.strip())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="VLSI CAD Flow and Circuit Analysis Tool")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_load = subparsers.add_parser("load_design", help="Load and parse a netlist")
    p_load.add_argument("netlist", help="Path to netlist file")
    p_load.add_argument("--output", help="Optional JSON output path")
    p_load.set_defaults(func=cmd_load_design)

    p_analysis = subparsers.add_parser("run_analysis", help="Run circuit and timing analysis")
    p_analysis.add_argument("netlist", help="Path to netlist file")
    p_analysis.add_argument("--plot-graph", help="Path to save circuit graph plot (PNG)")
    p_analysis.set_defaults(func=cmd_run_analysis)

    p_place = subparsers.add_parser("run_placement", help="Run placement and routing simulation")
    p_place.add_argument("netlist", help="Path to netlist file")
    p_place.add_argument("--iterations", type=int, default=10, help="Placement optimization iterations")
    p_place.add_argument("--plot-layout", help="Path to save placement layout plot (PNG)")
    p_place.set_defaults(func=cmd_run_placement)

    p_report = subparsers.add_parser("generate_report", help="Run full flow and generate reports")
    p_report.add_argument("netlist", help="Path to netlist file")
    p_report.add_argument("--iterations", type=int, default=10, help="Placement optimization iterations")
    p_report.add_argument("--fanout-limit", type=int, default=3, help="DRC fan-out limit")
    p_report.add_argument("--max-delay", type=float, default=10.0, help="DRC maximum critical delay")
    p_report.add_argument(
        "--output-prefix",
        default="reports/cad_report",
        help="Output prefix for report files (without extension)",
    )
    p_report.add_argument("--plot-graph", help="Path to save circuit graph plot (PNG)")
    p_report.add_argument("--plot-layout", help="Path to save placement plot (PNG)")
    p_report.add_argument(
        "--db-path",
        default="reports/runs.db",
        help="SQLite database path for run history",
    )
    p_report.set_defaults(func=cmd_generate_report)

    p_list = subparsers.add_parser("list_runs", help="List recent run records from SQLite")
    p_list.add_argument(
        "--db-path",
        default="reports/runs.db",
        help="SQLite database path for run history",
    )
    p_list.add_argument("--limit", type=int, default=20, help="Maximum runs to display")
    p_list.set_defaults(func=cmd_list_runs)

    p_compare = subparsers.add_parser("compare_runs", help="Compare two stored run records")
    p_compare.add_argument("run_a", type=int, help="Baseline run id")
    p_compare.add_argument("run_b", type=int, help="Target run id")
    p_compare.add_argument(
        "--db-path",
        default="reports/runs.db",
        help="SQLite database path for run history",
    )
    p_compare.set_defaults(func=cmd_compare_runs)

    p_perl = subparsers.add_parser(
        "perl_stats",
        help="Compute quick netlist stats with Perl utility",
    )
    p_perl.add_argument("netlist", help="Path to netlist file")
    p_perl.set_defaults(func=cmd_perl_stats)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    configure_logging(args.verbose)

    try:
        args.func(args)
    except Exception as exc:
        logging.getLogger(__name__).exception("Flow failed: %s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
