"""Ads metrics: spend, ROAS, CPA theo kỳ (tuần/tháng)."""
from __future__ import annotations

import pandas as pd

from analyze.periods import add_period
from core.models import AdsPoint, Granularity


def compute_ads_series(ads_daily: pd.DataFrame, granularity: Granularity) -> list[AdsPoint]:
    if ads_daily.empty:
        return []

    a = add_period(ads_daily, "date", granularity)
    agg = (
        a.groupby("period")
        .agg(
            cost=("cost", "sum"),
            clicks=("clicks", "sum"),
            impressions=("impressions", "sum"),
            conversions=("conversions", "sum"),
            conversion_value=("conversion_value", "sum"),
        )
        .reset_index()
        .sort_values("period")
    )

    points: list[AdsPoint] = []
    for _, row in agg.iterrows():
        cost = float(row["cost"])
        conversions = float(row["conversions"])
        conv_value = float(row["conversion_value"])
        points.append(
            AdsPoint(
                period=row["period"],
                cost=round(cost),
                clicks=int(row["clicks"]),
                impressions=int(row["impressions"]),
                conversions=round(conversions, 1),
                conversion_value=round(conv_value),
                roas=round(conv_value / cost, 2) if cost else None,
                cpa=round(cost / conversions) if conversions else None,
            )
        )
    return points
