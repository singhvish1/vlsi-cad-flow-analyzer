from __future__ import annotations

from typing import List, Set, Tuple

from .models import AnalysisResult, DRCResult, DRCViolation, PlacementResult


def run_drc(
    analysis: AnalysisResult,
    placement: PlacementResult,
    fanout_limit: int,
    max_delay: float,
) -> DRCResult:
    violations: List[DRCViolation] = []

    for gate_name, fo in analysis.fanout.items():
        if fo > fanout_limit:
            violations.append(
                DRCViolation(
                    violation_type="fanout_limit",
                    object_name=gate_name,
                    message=f"Fan-out {fo} exceeds limit {fanout_limit}",
                )
            )

    if analysis.critical_path_delay > max_delay:
        violations.append(
            DRCViolation(
                violation_type="timing_constraint",
                object_name=analysis.endpoint,
                message=(
                    f"Critical delay {analysis.critical_path_delay:.3f} exceeds max {max_delay:.3f}"
                ),
            )
        )

    occupied: Set[Tuple[int, int]] = set()
    for gate_name, pos in placement.positions.items():
        if pos in occupied:
            violations.append(
                DRCViolation(
                    violation_type="placement_overlap",
                    object_name=gate_name,
                    message=f"Gate overlaps at position {pos}",
                )
            )
        occupied.add(pos)

    return DRCResult(violations=violations)
