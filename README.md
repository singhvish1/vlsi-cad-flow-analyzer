# VLSI CAD Flow and Circuit Analysis Tool

This project implements a compact digital CAD flow in Python for small
combinational designs. It is intended for experimentation and coursework,
not signoff silicon implementation.

## Implemented Stages

- Netlist parse and structural checks
- Graph construction (gate dependency DAG)
- Fan-in/fan-out analysis
- Topological ordering
- Static timing propagation and critical path extraction
- 2D gate placement on a regular grid
- Manhattan routing with edge congestion counting
- Basic design rule checks:
	- fan-out threshold
	- max critical delay
	- placement overlap
- Report generation in JSON and plain text
- Optional plotting for graph and placement views
- Stage-level runtime metrics in generated reports
- SQLite-backed run history for tracking and comparisons
- Perl utility integration for quick netlist statistics

## Netlist Format

Example:

```text
INPUTS a b c
OUTPUTS y
GATE g1 AND a b n1 1.2
GATE g2 OR n1 c y 0.9
```

Gate record:

```text
GATE <name> <type> <in1> [in2 ...] <out> <delay>
```

Constraints enforced by parser:

- each gate output has a single driver
- all referenced input nets are defined
- all output nets have drivers
- graph must be acyclic

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## CLI Usage

```bash
python main.py load_design examples/sample_design.net
python main.py run_analysis examples/sample_design.net --plot-graph reports/graph.png
python main.py run_placement examples/sample_design.net --plot-layout reports/layout.png
python main.py generate_report examples/sample_design.net --output-prefix reports/sample_report
python main.py list_runs
python main.py compare_runs 1 2
python main.py perl_stats examples/sample_design.net
```

Common options for full-flow reporting:

- `--fanout-limit <int>`
- `--max-delay <float>`
- `--iterations <int>`
- `--db-path <path>`

## Output Artifacts

- `*.json`: full structured report
- `*.txt`: summary with timing, wire length, area, and DRC status
- `*.png`: optional graph/layout plots
- `runs.db`: SQLite run history database (default path: `reports/runs.db`)

## Run History

Each `generate_report` invocation stores run metadata in SQLite, including:

- timestamp and design name
- critical delay, wire length, area, violations
- paths to generated reports
- stage timing metrics and run parameters

Use `list_runs` and `compare_runs` to inspect trends and compare optimization changes.

## CI and Tests

- Unit test: `tests/test_flow.py`
- CI workflow: `.github/workflows/ci.yml`
- Local run:

```bash
python -m unittest discover -s tests -v
```

## Current Modeling Assumptions

- Combinational logic only
- Single delay value per gate
- Manhattan routing without layer assignment
- Heuristic placement via local swaps
