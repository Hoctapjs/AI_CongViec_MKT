"""Helper chuẩn hóa period (tuần/tháng) dùng chung cho mọi module analyze."""
from __future__ import annotations

import pandas as pd

from core.models import Granularity


def period_label(dt: pd.Series, granularity: Granularity) -> pd.Series:
    """Chuyển datetime -> nhãn period, vd '2026-W28' (tuần) hoặc '2026-07' (tháng)."""
    dt = pd.to_datetime(dt)
    if granularity == "weekly":
        iso = dt.dt.isocalendar()
        return iso["year"].astype(str) + "-W" + iso["week"].astype(int).map("{:02d}".format)
    return dt.dt.strftime("%Y-%m")


def add_period(df: pd.DataFrame, date_col: str, granularity: Granularity) -> pd.DataFrame:
    out = df.copy()
    out["period"] = period_label(out[date_col], granularity)
    return out


def pct_change(current: float, previous: float | None) -> float | None:
    """% thay đổi so với kỳ trước; None nếu không có kỳ trước hoặc previous == 0."""
    if previous is None or previous == 0:
        return None
    return round((current - previous) / previous * 100, 1)
