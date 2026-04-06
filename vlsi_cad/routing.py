from __future__ import annotations

import logging
from collections import defaultdict
from typing import Dict, Tuple

from .models import NetlistDesign, PlacementResult, RoutingResult

logger = logging.getLogger(__name__)


def _manhattan_path(a: Tuple[int, int], b: Tuple[int, int]):
    x1, y1 = a
    x2, y2 = b

    x, y = x1, y1
    while x != x2:
        nx = x + (1 if x2 > x else -1)
        yield (x, y), (nx, y)
        x = nx
    while y != y2:
        ny = y + (1 if y2 > y else -1)
        yield (x, y), (x, ny)
        y = ny


def route_design(design: NetlistDesign, placement: PlacementResult) -> RoutingResult:
    positions = placement.positions
    net_driver = {gate.output: gate.name for gate in design.gates.values()}

    net_lengths: Dict[str, int] = defaultdict(int)
    congestion: Dict[Tuple[Tuple[int, int], Tuple[int, int]], int] = defaultdict(int)

    for gate in design.gates.values():
        sink = positions[gate.name]
        for net in gate.inputs:
            driver_gate = net_driver.get(net)
            if driver_gate is None:
                continue
            src = positions[driver_gate]
            path_edges = list(_manhattan_path(src, sink))
            net_lengths[net] += len(path_edges)
            for edge in path_edges:
                congestion[edge] += 1

    total_wire_length = sum(net_lengths.values())
    logger.info("Routing complete: total wire length=%d", total_wire_length)

    return RoutingResult(
        net_lengths=dict(net_lengths),
        total_wire_length=total_wire_length,
        congestion=dict(congestion),
    )
