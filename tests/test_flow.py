from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from vlsi_cad.analysis import run_analysis
from vlsi_cad.drc import run_drc
from vlsi_cad.parser import parse_netlist
from vlsi_cad.placement import place_gates
from vlsi_cad.reporting import build_report_dict
from vlsi_cad.routing import route_design


SAMPLE_NETLIST = """\
INPUTS a b c d
OUTPUTS y z
GATE g1 AND a b n1 1.2
GATE g2 OR c d n2 1.1
GATE g3 XOR n1 n2 n3 2.0
GATE g4 NOT n3 y 0.6
GATE g5 NAND n1 n2 z 1.5
"""


class FlowTest(unittest.TestCase):
    def test_full_flow_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "design.net"
            path.write_text(SAMPLE_NETLIST, encoding="utf-8")

            design = parse_netlist(str(path))
            analysis = run_analysis(design)
            placement = place_gates(design, iterations=5)
            routing = route_design(design, placement)
            drc = run_drc(analysis, placement, fanout_limit=3, max_delay=10.0)
            report = build_report_dict(design, analysis, placement, routing, drc)

            self.assertEqual(design.name, "design")
            self.assertGreater(analysis.critical_path_delay, 0.0)
            self.assertGreaterEqual(routing.total_wire_length, 0)
            self.assertIn("timing", report)
            self.assertIn("routing", report)
            self.assertTrue(drc.is_clean)


if __name__ == "__main__":
    unittest.main()
