"""Revenue trend + AOV + revenue per session theo tuần/tháng.

Code tính toàn bộ; kết quả trả về list[RevenuePoint] để đưa cho LLM.
"""
from __future__ import annotations

import pandas as pd

from analyze.periods import add_period, pct_change
from core.models import Granularity, RevenuePoint


def compute_revenue_series(
    orders: pd.DataFrame,
    sessions: pd.DataFrame,
    granularity: Granularity,
) -> list[RevenuePoint]:
    if orders.empty:
        return []

    # Revenue + số đơn theo period
    o = add_period(orders, "created_at", granularity)
    rev = (
        o.groupby("period")
        .agg(revenue=("total_price", "sum"), orders=("order_id", "count"))
        .reset_index()
    )

    # Sessions theo period (tổng mọi source)
    if not sessions.empty:
        s = add_period(sessions, "date", granularity)
        sess = s.groupby("period").agg(sessions=("sessions", "sum")).reset_index()
        rev = rev.merge(sess, on="period", how="left")
    else:
        rev["sessions"] = 0

    rev["sessions"] = rev["sessions"].fillna(0).astype(int)
    rev = rev.sort_values("period").reset_index(drop=True)

    points: list[RevenuePoint] = []
    prev_rev: float | None = None
    for _, row in rev.iterrows():
        revenue = float(row["revenue"])
        n_orders = int(row["orders"])
        n_sessions = int(row["sessions"])
        points.append(
            RevenuePoint(
                period=row["period"],
                revenue=round(revenue),
                orders=n_orders,
                sessions=n_sessions,
                aov=round(revenue / n_orders) if n_orders else 0.0,
                revenue_per_session=round(revenue / n_sessions, 1) if n_sessions else 0.0,
                pct_change_vs_prev=pct_change(revenue, prev_rev),
            )
        )
        prev_rev = revenue
    return points
