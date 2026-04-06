from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, List


def init_db(db_path: str) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                design_name TEXT NOT NULL,
                netlist_path TEXT NOT NULL,
                critical_delay REAL NOT NULL,
                total_wire_length INTEGER NOT NULL,
                area_estimate REAL NOT NULL,
                drc_clean INTEGER NOT NULL,
                violation_count INTEGER NOT NULL,
                report_json_path TEXT NOT NULL,
                report_txt_path TEXT NOT NULL,
                metadata_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_run(db_path: str, row: Dict) -> int:
    init_db(db_path)

    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO runs (
                created_at,
                design_name,
                netlist_path,
                critical_delay,
                total_wire_length,
                area_estimate,
                drc_clean,
                violation_count,
                report_json_path,
                report_txt_path,
                metadata_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["created_at"],
                row["design_name"],
                row["netlist_path"],
                row["critical_delay"],
                row["total_wire_length"],
                row["area_estimate"],
                int(bool(row["drc_clean"])),
                row["violation_count"],
                row["report_json_path"],
                row["report_txt_path"],
                json.dumps(row.get("metadata", {}), sort_keys=True),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_runs(db_path: str, limit: int = 20) -> List[Dict]:
    init_db(db_path)

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT
                id,
                created_at,
                design_name,
                netlist_path,
                critical_delay,
                total_wire_length,
                area_estimate,
                drc_clean,
                violation_count,
                report_json_path,
                report_txt_path,
                metadata_json
            FROM runs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [_row_to_dict(row) for row in rows]


def get_run(db_path: str, run_id: int) -> Dict:
    init_db(db_path)

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT
                id,
                created_at,
                design_name,
                netlist_path,
                critical_delay,
                total_wire_length,
                area_estimate,
                drc_clean,
                violation_count,
                report_json_path,
                report_txt_path,
                metadata_json
            FROM runs
            WHERE id = ?
            """,
            (run_id,),
        ).fetchone()

    if row is None:
        raise ValueError(f"Run id {run_id} not found in database")

    return _row_to_dict(row)


def compare_runs(db_path: str, run_a: int, run_b: int) -> Dict:
    a = get_run(db_path, run_a)
    b = get_run(db_path, run_b)

    return {
        "run_a": a,
        "run_b": b,
        "delta": {
            "critical_delay": b["critical_delay"] - a["critical_delay"],
            "total_wire_length": b["total_wire_length"] - a["total_wire_length"],
            "area_estimate": b["area_estimate"] - a["area_estimate"],
            "violation_count": b["violation_count"] - a["violation_count"],
        },
    }


def _row_to_dict(row: sqlite3.Row) -> Dict:
    return {
        "id": int(row["id"]),
        "created_at": row["created_at"],
        "design_name": row["design_name"],
        "netlist_path": row["netlist_path"],
        "critical_delay": float(row["critical_delay"]),
        "total_wire_length": int(row["total_wire_length"]),
        "area_estimate": float(row["area_estimate"]),
        "drc_clean": bool(row["drc_clean"]),
        "violation_count": int(row["violation_count"]),
        "report_json_path": row["report_json_path"],
        "report_txt_path": row["report_txt_path"],
        "metadata": json.loads(row["metadata_json"]),
    }
