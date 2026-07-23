"""Product group trends: nhóm SP nào tăng/giảm sales.

So sánh nửa sau khoảng ngày (current) vs nửa đầu (previous) để xác định direction.
Parse line_items_json -> revenue theo nhóm sản phẩm.
"""
from __future__ import annotations

import json

import pandas as pd

from analyze.periods import pct_change
from core.models import ProductGroupTrend


def _explode_line_items(orders: pd.DataFrame, group_key: str = "product_type") -> pd.DataFrame:
    """Trả về DataFrame: created_at, group, line_revenue (price*quantity)."""
    rows = []
    for _, o in orders.iterrows():
        try:
            items = json.loads(o["line_items_json"]) if o.get("line_items_json") else []
        except (json.JSONDecodeError, TypeError):
            items = []
        for it in items:
            group = it.get(group_key) or it.get("product_type") or "Khác"
            qty = it.get("quantity", 1)
            price = it.get("price", 0)
            rows.append({
                "created_at": o["created_at"],
                "group": group,
                "line_revenue": float(price) * float(qty),
            })
    return pd.DataFrame(rows)


def compute_product_trends(
    orders: pd.DataFrame,
    group_key: str = "product_type",
) -> list[ProductGroupTrend]:
    if orders.empty:
        return []

    exploded = _explode_line_items(orders, group_key)
    if exploded.empty:
        return []

    exploded["created_at"] = pd.to_datetime(exploded["created_at"])
    midpoint = exploded["created_at"].min() + (
        exploded["created_at"].max() - exploded["created_at"].min()
    ) / 2

    current = exploded[exploded["created_at"] >= midpoint]
    previous = exploded[exploded["created_at"] < midpoint]

    cur_by_group = current.groupby("group")["line_revenue"].sum()
    prev_by_group = previous.groupby("group")["line_revenue"].sum()

    all_groups = sorted(set(cur_by_group.index) | set(prev_by_group.index))
    trends: list[ProductGroupTrend] = []
    for g in all_groups:
        cur = float(cur_by_group.get(g, 0.0))
        prev = float(prev_by_group.get(g, 0.0))
        change = pct_change(cur, prev)
        if change is None:
            direction = "up" if cur > 0 else "flat"
        elif change > 5:
            direction = "up"
        elif change < -5:
            direction = "down"
        else:
            direction = "flat"
        trends.append(
            ProductGroupTrend(
                group=g,
                revenue_current=round(cur),
                revenue_previous=round(prev),
                pct_change=change,
                direction=direction,
            )
        )
    # sắp xếp: biến động mạnh nhất lên đầu
    trends.sort(key=lambda t: abs(t.pct_change or 0), reverse=True)
    return trends
