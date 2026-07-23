"""SQLite store: raw data + run history.

Dùng sqlite3 thuần cho gọn, không cần ORM ở giai đoạn này.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "reporter.db"

RAW_TABLES = {
    "orders": "order_id, created_at, total_price, currency, source, line_items_json",
    "sessions": "date, source, sessions",
    "ads_daily": "date, campaign, cost, clicks, impressions, conversions, conversion_value",
    "ad_periods": "start_date, end_date, status, note",
}


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS run_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_at TEXT NOT NULL,
                start_date TEXT,
                end_date TEXT,
                granularity TEXT,
                used_mock INTEGER,
                metrics_json TEXT,
                report_json TEXT
            )
            """
        )
        conn.commit()


def save_raw(name: str, df: pd.DataFrame) -> None:
    """Ghi đè bảng raw (mỗi lần chạy nạp lại toàn bộ khoảng ngày)."""
    if name not in RAW_TABLES:
        raise ValueError(f"Unknown raw table: {name}")
    with _connect() as conn:
        df.to_sql(name, conn, if_exists="replace", index=False)


def load_raw(name: str) -> pd.DataFrame:
    with _connect() as conn:
        try:
            return pd.read_sql(f"SELECT * FROM {name}", conn)
        except Exception:
            return pd.DataFrame()


def save_run(
    start: date,
    end: date,
    granularity: str,
    used_mock: bool,
    metrics_json: str,
    report_json: Optional[str] = None,
) -> int:
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO run_history
                (run_at, start_date, end_date, granularity, used_mock, metrics_json, report_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                start.isoformat(),
                end.isoformat(),
                granularity,
                int(used_mock),
                metrics_json,
                report_json,
            ),
        )
        conn.commit()
        return cur.lastrowid


def load_runs(limit: int = 50) -> pd.DataFrame:
    with _connect() as conn:
        try:
            return pd.read_sql(
                "SELECT id, run_at, start_date, end_date, granularity, used_mock "
                "FROM run_history ORDER BY id DESC LIMIT ?",
                conn,
                params=(limit,),
            )
        except Exception:
            return pd.DataFrame()


def load_run_detail(run_id: int) -> Optional[dict]:
    with _connect() as conn:
        cur = conn.execute("SELECT * FROM run_history WHERE id = ?", (run_id,))
        row = cur.fetchone()
        if not row:
            return None
        cols = [c[0] for c in cur.description]
        rec = dict(zip(cols, row))
        for k in ("metrics_json", "report_json"):
            if rec.get(k):
                try:
                    rec[k] = json.loads(rec[k])
                except Exception:
                    pass
        return rec
