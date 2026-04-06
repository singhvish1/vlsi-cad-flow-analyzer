from __future__ import annotations

import logging
from typing import Dict, List, Tuple

import networkx as nx

from .models import AnalysisResult, NetlistDesign
from .parser import build_gate_graph, build_io_expanded_graph

logger = logging.getLogger(__name__)


def compute_fanin_fanout(design: NetlistDesign) -> Tuple[Dict[str, int], Dict[str, int]]:
    fanin = {gate.name: len(gate.inputs) for gate in design.gates.values()}

    fanout = {gate_name: 0 for gate_name in design.gates}
    net_driver = {gate.output: gate.name for gate in design.gates.values()}

    for gate in design.gates.values():
        for input_net in gate.inputs:
            driver = net_driver.get(input_net)
            if driver:
                fanout[driver] += 1

    for out_net in design.outputs:
        driver = net_driver.get(out_net)
        if driver:
            fanout[driver] += 1

    return fanin, fanout


def topological_sort_gates(design: NetlistDesign) -> List[str]:
    graph = build_gate_graph(design)
    order = list(nx.topological_sort(graph))
    logger.info("Topological sort complete with %d gates", len(order))
    return order


def compute_timing(design: NetlistDesign) -> Tuple[Dict[str, float], List[str], float, str]:
    graph, pi_nodes, po_nodes = build_io_expanded_graph(design)

    node_delay: Dict[str, float] = {
        node: graph.nodes[node].get("delay", 0.0) for node in graph.nodes
    }

    arrival: Dict[str, float] = {node: float("-inf") for node in graph.nodes}
    pred: Dict[str, str | None] = {node: None for node in graph.nodes}

    for pi in pi_nodes:
        arrival[pi] = 0.0

    topo_order = list(nx.topological_sort(graph))
    for node in topo_order:
        if arrival[node] == float("-inf"):
            continue

        for succ in graph.successors(node):
            candidate = arrival[node] + node_delay[succ]
            if candidate > arrival[succ]:
                arrival[succ] = candidate
                pred[succ] = node

    endpoint = max(po_nodes, key=lambda n: arrival[n])
    critical_delay = arrival[endpoint]

    critical_path: List[str] = []
    current = endpoint
    while current is not None:
        critical_path.append(current)
        current = pred[current]
    critical_path.reverse()

    return arrival, critical_path, critical_delay, endpoint


def run_analysis(design: NetlistDesign) -> AnalysisResult:
    fanin, fanout = compute_fanin_fanout(design)
    topo = topological_sort_gates(design)
    arrival, critical_path, critical_delay, endpoint = compute_timing(design)

    logger.info("Critical path delay: %.3f (endpoint %s)", critical_delay, endpoint)

    return AnalysisResult(
        fanin=fanin,
        fanout=fanout,
        topological_order=topo,
        arrival_times=arrival,
        critical_path=critical_path,
        critical_path_delay=critical_delay,
        endpoint=endpoint,
    )
