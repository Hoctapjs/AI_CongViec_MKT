"""Gộp toàn bộ analyze -> MetricsBundle (input cho LLM).

Đọc raw data từ SQLite, tính mọi metric, trả về bundle typed.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from analyze.ads import compute_ads_series
from analyze.incrementality import compute_incrementality
from analyze.revenue import compute_revenue_series
from analyze.unit_economics import compute_product_trends
from core.config import AnalysisConfig
from core.models import AdPeriod, Granularity, MetricsBundle
from store import db


def _ad_periods_from_db() -> list[AdPeriod]:
    df = db.load_raw("ad_periods")
    if df.empty:
        return []
    periods = []
    for _, r in df.iterrows():
        periods.append(AdPeriod(
            start_date=pd.to_datetime(r["start_date"]).date(),
            end_date=pd.to_datetime(r["end_date"]).date(),
            status=r["status"],
            note=str(r.get("note") or ""),
        ))
    return periods


def build_metrics(
    start: date,
    end: date,
    granularity: Granularity,
    analysis_cfg: AnalysisConfig | None = None,
) -> MetricsBundle:
    orders = db.load_raw("orders")
    sessions = db.load_raw("sessions")
    ads_daily = db.load_raw("ads_daily")

    # ad_periods: ưu tiên cấu hình người dùng, fallback DB (mock)
    if analysis_cfg and analysis_cfg.ad_periods:
        ad_periods = analysis_cfg.ad_periods
    else:
        ad_periods = _ad_periods_from_db()

    group_key = (analysis_cfg.product_grouping if analysis_cfg else "product_type")

    return MetricsBundle(
        date_range=(start, end),
        granularity=granularity,
        revenue_series=compute_revenue_series(orders, sessions, granularity),
        product_trends=compute_product_trends(orders, group_key),
        ads_series=compute_ads_series(ads_daily, granularity),
        incrementality=compute_incrementality(orders, ads_daily, ad_periods),
    )
