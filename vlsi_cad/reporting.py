from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from .models import AnalysisResult, DRCResult, NetlistDesign, PlacementResult, RoutingResult

GATE_AREA = {
    "INV": 1.0,
    "NOT": 1.0,
    "BUF": 1.0,
    "NAND": 1.2,
    "NOR": 1.2,
    "AND": 1.5,
    "OR": 1.5,
    "XOR": 2.0,
}


def estimate_area(design: NetlistDesign) -> float:
    area = 0.0
    for gate in design.gates.values():
        area += GATE_AREA.get(gate.gate_type.upper(), 1.5)
    return area


def build_report_dict(
    design: NetlistDesign,
    analysis: AnalysisResult,
    placement: PlacementResult,
    routing: RoutingResult,
    drc: DRCResult,
    metadata: Dict | None = None,
    stage_times: Dict[str, float] | None = None,
) -> Dict:
    return {
        "design": design.to_dict(),
        "timing": {
            "critical_path": analysis.critical_path,
            "critical_path_delay": analysis.critical_path_delay,
            "endpoint": analysis.endpoint,
            "arrival_times": analysis.arrival_times,
        },
        "connectivity": {
            "fanin": analysis.fanin,
            "fanout": analysis.fanout,
            "topological_order": analysis.topological_order,
        },
        "placement": {
            "grid": {"width": placement.width, "height": placement.height},
            "positions": placement.positions,
        },
        "routing": {
            "net_lengths": routing.net_lengths,
            "total_wire_length": routing.total_wire_length,
            "congestion_edges": len(routing.congestion),
            "max_edge_congestion": max(routing.congestion.values()) if routing.congestion else 0,
        },
        "area_estimate": estimate_area(design),
        "violations": [
            {
                "type": violation.violation_type,
                "object": violation.object_name,
                "message": violation.message,
            }
            for violation in drc.violations
        ],
        "drc_clean": drc.is_clean,
        "metadata": metadata or {},
        "stage_times_seconds": stage_times or {},
    }


def write_reports(report_data: Dict, output_prefix: str) -> Dict[str, str]:
    prefix_path = Path(output_prefix)
    prefix_path.parent.mkdir(parents=True, exist_ok=True)

    json_path = prefix_path.with_suffix(".json")
    txt_path = prefix_path.with_suffix(".txt")

    json_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

    lines = [
        f"Design: {report_data['design']['name']}",
        f"Gate count: {len(report_data['design']['gates'])}",
        f"Critical path delay: {report_data['timing']['critical_path_delay']:.3f}",
        f"Total wire length: {report_data['routing']['total_wire_length']}",
        f"Area estimate: {report_data['area_estimate']:.2f}",
        f"DRC clean: {report_data['drc_clean']}",
        f"Stage timing available: {bool(report_data.get('stage_times_seconds'))}",
        "Violations:",
    ]

    if report_data["violations"]:
        for violation in report_data["violations"]:
            lines.append(
                f" - [{violation['type']}] {violation['object']}: {violation['message']}"
            )
    else:
        lines.append(" - None")

    txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {"json": str(json_path), "text": str(txt_path)}
