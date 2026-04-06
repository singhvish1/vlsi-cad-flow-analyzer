from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class Gate:
    name: str
    gate_type: str
    inputs: List[str]
    output: str
    delay: float


@dataclass
class NetlistDesign:
    name: str
    inputs: List[str] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)
    gates: Dict[str, Gate] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "gates": {
                gate_name: {
                    "type": gate.gate_type,
                    "inputs": gate.inputs,
                    "output": gate.output,
                    "delay": gate.delay,
                }
                for gate_name, gate in self.gates.items()
            },
        }


@dataclass
class AnalysisResult:
    fanin: Dict[str, int]
    fanout: Dict[str, int]
    topological_order: List[str]
    arrival_times: Dict[str, float]
    critical_path: List[str]
    critical_path_delay: float
    endpoint: str


@dataclass
class PlacementResult:
    positions: Dict[str, Tuple[int, int]]
    width: int
    height: int


@dataclass
class RoutingResult:
    net_lengths: Dict[str, int]
    total_wire_length: int
    congestion: Dict[Tuple[Tuple[int, int], Tuple[int, int]], int]


@dataclass
class DRCViolation:
    violation_type: str
    message: str
    object_name: str


@dataclass
class DRCResult:
    violations: List[DRCViolation]

    @property
    def is_clean(self) -> bool:
        return len(self.violations) == 0
