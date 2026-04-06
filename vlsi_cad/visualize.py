from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import networkx as nx

from .models import NetlistDesign, PlacementResult
from .parser import build_gate_graph


def plot_circuit_graph(design: NetlistDesign, output_path: Optional[str] = None) -> None:
    graph = build_gate_graph(design)
    plt.figure(figsize=(8, 6))
    pos = nx.spring_layout(graph, seed=42)
    nx.draw_networkx(graph, pos=pos, with_labels=True, node_size=1400, font_size=8)
    plt.title(f"Circuit Dependency Graph: {design.name}")
    plt.axis("off")

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, bbox_inches="tight")
    else:
        plt.show()
    plt.close()


def plot_placement_layout(
    design: NetlistDesign,
    placement: PlacementResult,
    output_path: Optional[str] = None,
) -> None:
    plt.figure(figsize=(8, 6))

    xs = [pos[0] for pos in placement.positions.values()]
    ys = [pos[1] for pos in placement.positions.values()]
    plt.scatter(xs, ys, s=350, marker="s")

    for gate_name, (x, y) in placement.positions.items():
        plt.text(x, y, gate_name, ha="center", va="center", fontsize=8, color="white")

    net_driver = {gate.output: gate.name for gate in design.gates.values()}
    for gate in design.gates.values():
        gx, gy = placement.positions[gate.name]
        for net in gate.inputs:
            if net not in net_driver:
                continue
            sx, sy = placement.positions[net_driver[net]]
            plt.plot([sx, gx], [sy, gy], alpha=0.4)

    plt.gca().invert_yaxis()
    plt.grid(True, alpha=0.3)
    plt.title(f"Placement Layout: {design.name}")
    plt.xlabel("X")
    plt.ylabel("Y")

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, bbox_inches="tight")
    else:
        plt.show()
    plt.close()
