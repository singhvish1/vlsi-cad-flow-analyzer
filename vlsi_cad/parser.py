from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Set, Tuple

import networkx as nx

from .models import Gate, NetlistDesign

logger = logging.getLogger(__name__)


class NetlistParseError(Exception):
    pass


def _parse_gate_tokens(tokens: List[str], line_no: int) -> Gate:
    if len(tokens) < 6:
        raise NetlistParseError(
            f"Line {line_no}: GATE format is 'GATE <name> <type> <in1> [in2 ...] <out> <delay>'"
        )

    name = tokens[1]
    gate_type = tokens[2]
    delay_token = tokens[-1]
    output = tokens[-2]
    inputs = tokens[3:-2]

    if not inputs:
        raise NetlistParseError(f"Line {line_no}: gate '{name}' has no inputs")

    try:
        delay = float(delay_token)
    except ValueError as exc:
        raise NetlistParseError(
            f"Line {line_no}: invalid delay '{delay_token}' for gate '{name}'"
        ) from exc

    return Gate(name=name, gate_type=gate_type, inputs=inputs, output=output, delay=delay)


def parse_netlist(file_path: str) -> NetlistDesign:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Netlist file not found: {file_path}")

    design = NetlistDesign(name=path.stem)
    seen_gate_outputs: Set[str] = set()

    logger.info("Parsing netlist: %s", file_path)
    lines = path.read_text(encoding="utf-8").splitlines()

    for i, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        tokens = line.split()
        keyword = tokens[0].upper()

        if keyword == "INPUTS":
            design.inputs.extend(tokens[1:])
        elif keyword == "OUTPUTS":
            design.outputs.extend(tokens[1:])
        elif keyword == "GATE":
            gate = _parse_gate_tokens(tokens, i)
            if gate.name in design.gates:
                raise NetlistParseError(f"Line {i}: duplicate gate name '{gate.name}'")
            if gate.output in seen_gate_outputs:
                raise NetlistParseError(
                    f"Line {i}: multiple drivers for net '{gate.output}'"
                )
            design.gates[gate.name] = gate
            seen_gate_outputs.add(gate.output)
        else:
            raise NetlistParseError(f"Line {i}: unknown keyword '{tokens[0]}'")

    if not design.inputs:
        raise NetlistParseError("No INPUTS declared")
    if not design.outputs:
        raise NetlistParseError("No OUTPUTS declared")
    if not design.gates:
        raise NetlistParseError("No GATE entries declared")

    logger.info(
        "Parsed design '%s' with %d inputs, %d outputs, %d gates",
        design.name,
        len(design.inputs),
        len(design.outputs),
        len(design.gates),
    )
    return design


def build_gate_graph(design: NetlistDesign) -> nx.DiGraph:
    graph = nx.DiGraph()

    for gate_name in design.gates:
        graph.add_node(gate_name)

    net_driver: Dict[str, str] = {}
    for gate in design.gates.values():
        net_driver[gate.output] = gate.name

    for gate in design.gates.values():
        for input_net in gate.inputs:
            if input_net in net_driver:
                graph.add_edge(net_driver[input_net], gate.name, net=input_net)

    if not nx.is_directed_acyclic_graph(graph):
        raise NetlistParseError("Gate dependency graph contains cycles")

    return graph


def build_io_expanded_graph(design: NetlistDesign) -> Tuple[nx.DiGraph, List[str], List[str]]:
    graph = nx.DiGraph()

    pi_nodes = [f"PI:{pin}" for pin in design.inputs]
    po_nodes = [f"PO:{pin}" for pin in design.outputs]

    for pi in pi_nodes:
        graph.add_node(pi, kind="pi")

    for gate_name, gate in design.gates.items():
        graph.add_node(gate_name, kind="gate", delay=gate.delay)

    for po in po_nodes:
        graph.add_node(po, kind="po")

    net_driver: Dict[str, str] = {}
    for pin in design.inputs:
        net_driver[pin] = f"PI:{pin}"

    for gate in design.gates.values():
        if gate.output in net_driver:
            raise NetlistParseError(f"Multiple drivers for net '{gate.output}'")
        net_driver[gate.output] = gate.name

    for gate in design.gates.values():
        for input_net in gate.inputs:
            driver = net_driver.get(input_net)
            if driver is None:
                raise NetlistParseError(
                    f"Undefined net '{input_net}' used by gate '{gate.name}'"
                )
            graph.add_edge(driver, gate.name, net=input_net)

    for out in design.outputs:
        driver = net_driver.get(out)
        if driver is None:
            raise NetlistParseError(f"OUTPUT net '{out}' has no driver")
        graph.add_edge(driver, f"PO:{out}", net=out)

    if not nx.is_directed_acyclic_graph(graph):
        raise NetlistParseError("Expanded circuit graph contains cycles")

    return graph, pi_nodes, po_nodes
