from __future__ import annotations

import logging
import math
from typing import Dict, List, Set, Tuple

from .models import NetlistDesign, PlacementResult

logger = logging.getLogger(__name__)


def _build_connectivity(design: NetlistDesign) -> Dict[str, Set[str]]:
    net_driver = {gate.output: gate.name for gate in design.gates.values()}
    adjacency = {gate_name: set() for gate_name in design.gates}

    for gate in design.gates.values():
        for net in gate.inputs:
            if net in net_driver:
                driver = net_driver[net]
                adjacency[driver].add(gate.name)
                adjacency[gate.name].add(driver)

    return adjacency


def _estimate_wirelength(positions: Dict[str, Tuple[int, int]], design: NetlistDesign) -> int:
    net_driver = {gate.output: gate.name for gate in design.gates.values()}
    total = 0
    for gate in design.gates.values():
        gx, gy = positions[gate.name]
        for net in gate.inputs:
            driver = net_driver.get(net)
            if driver and driver in positions:
                dx, dy = positions[driver]
                total += abs(gx - dx) + abs(gy - dy)
    return total


def place_gates(design: NetlistDesign, iterations: int = 10) -> PlacementResult:
    gate_names = list(design.gates.keys())
    gate_count = len(gate_names)

    grid_side = math.ceil(math.sqrt(gate_count))
    width = max(grid_side, 1)
    height = max(grid_side, 1)

    positions: Dict[str, Tuple[int, int]] = {}
    for idx, gate_name in enumerate(gate_names):
        x = idx % width
        y = idx // width
        positions[gate_name] = (x, y)

    adjacency = _build_connectivity(design)

    def score_for_position(gate_name: str, candidate: Tuple[int, int]) -> int:
        sx, sy = candidate
        score = 0
        for neighbor in adjacency[gate_name]:
            nx, ny = positions[neighbor]
            score += abs(sx - nx) + abs(sy - ny)
        return score

    cells: List[Tuple[int, int]] = [(x, y) for y in range(height) for x in range(width)]

    for _ in range(iterations):
        improved = False
        for gate_name in gate_names:
            current = positions[gate_name]
            current_score = score_for_position(gate_name, current)
            best_cell = current
            best_score = current_score

            occupied = {pos: g for g, pos in positions.items()}

            for cell in cells:
                if cell == current:
                    continue
                other_gate = occupied.get(cell)
                if other_gate is None:
                    continue

                positions[gate_name], positions[other_gate] = cell, current
                swap_score = score_for_position(gate_name, cell) + score_for_position(other_gate, current)

                if swap_score < best_score:
                    best_score = swap_score
                    best_cell = cell

                positions[gate_name], positions[other_gate] = current, cell

            if best_cell != current:
                other_gate = occupied[best_cell]
                positions[gate_name], positions[other_gate] = best_cell, current
                improved = True

        if not improved:
            break

    wire_length = _estimate_wirelength(positions, design)
    logger.info("Placement complete: estimated wire length=%d", wire_length)

    return PlacementResult(positions=positions, width=width, height=height)
