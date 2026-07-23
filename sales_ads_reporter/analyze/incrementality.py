"""LÕI: đo incrementality Google Ads ở mức ON vs OFF theo thời gian.

Câu hỏi trả lời: Ads tạo ra tăng trưởng THỰC (incremental) hay chỉ kéo traffic/ăn mòn organic?

Phương pháp (quasi-experiment, KHÔNG phải RCT):
1. Gán từng ngày là ON hay OFF dựa trên ad_periods.
2. Chuẩn hóa theo NGÀY (revenue trung bình/ngày) vì số ngày ON/OFF khác nhau.
3. Baseline OFF = revenue tổng trung bình/ngày trong các ngày OFF.
   Lift/ngày = revenue tổng/ngày (ON) - baseline OFF.
4. iROAS = (lift/ngày * số ngày ON) / tổng spend ON.
5. Cannibalization = organic revenue/ngày giảm bao nhiêu % khi bật Ads.

Hạn chế phải ghi rõ: chưa kiểm soát confounders (khuyến mãi, mùa vụ, PR).
"""
from __future__ import annotations

import pandas as pd

from core.models import AdPeriod, IncrementalityResult

CONFIDENCE_NOTE = (
    "Quasi-experiment (so sánh ON vs OFF theo thời gian), không phải thí nghiệm ngẫu nhiên. "
    "Chưa kiểm soát confounders: khuyến mãi, mùa vụ, PR, thay đổi giá. "
    "Cần nhiều chu kỳ ON/OFF để tăng độ tin cậy."
)


def _daily_revenue_by_source(orders: pd.DataFrame) -> pd.DataFrame:
    """Trả về: date (date), source, revenue."""
    o = orders.copy()
    o["date"] = pd.to_datetime(o["created_at"]).dt.date
    return o.groupby(["date", "source"])["total_price"].sum().reset_index(name="revenue")


def _label_days(dates: pd.Series, periods: list[AdPeriod]) -> pd.Series:
    """Gán mỗi ngày -> 'ON'/'OFF'/None dựa trên ad_periods."""
    def classify(d):
        for p in periods:
            if p.start_date <= d <= p.end_date:
                return p.status
        return None
    return dates.map(classify)


def compute_incrementality(
    orders: pd.DataFrame,
    ads_daily: pd.DataFrame,
    ad_periods: list[AdPeriod],
) -> IncrementalityResult | None:
    if orders.empty or not ad_periods:
        return None

    daily = _daily_revenue_by_source(orders)
    # revenue tổng mỗi ngày (mọi source)
    total_by_day = daily.groupby("date")["revenue"].sum().reset_index()
    total_by_day["status"] = _label_days(total_by_day["date"], ad_periods)

    # revenue organic mỗi ngày
    organic = daily[daily["source"] == "organic"].groupby("date")["revenue"].sum().reset_index()
    organic["status"] = _label_days(organic["date"], ad_periods)

    on_days = total_by_day[total_by_day["status"] == "ON"]
    off_days = total_by_day[total_by_day["status"] == "OFF"]
    if on_days.empty or off_days.empty:
        return None  # cần cả ON lẫn OFF mới so sánh được

    n_on = len(on_days)
    total_rev_on = float(on_days["revenue"].sum())
    avg_rev_on = total_rev_on / n_on
    avg_rev_off = float(off_days["revenue"].mean())  # baseline/ngày

    # Lift/ngày và quy ra toàn giai đoạn ON
    lift_per_day = avg_rev_on - avg_rev_off
    total_lift_on = lift_per_day * n_on

    # Spend trong các ngày ON
    spend_on = 0.0
    if not ads_daily.empty:
        a = ads_daily.copy()
        a["date"] = pd.to_datetime(a["date"]).dt.date
        a["status"] = _label_days(a["date"], ad_periods)
        spend_on = float(a[a["status"] == "ON"]["cost"].sum())

    iroas = round(total_lift_on / spend_on, 2) if spend_on else None

    # Cannibalization: organic/ngày ON vs OFF
    org_on = organic[organic["status"] == "ON"]["revenue"]
    org_off = organic[organic["status"] == "OFF"]["revenue"]
    organic_rev_on = float(org_on.mean()) if not org_on.empty else 0.0
    organic_rev_off = float(org_off.mean()) if not org_off.empty else 0.0
    cannibalization_pct = None
    if organic_rev_off > 0:
        cannibalization_pct = round((organic_rev_off - organic_rev_on) / organic_rev_off * 100, 1)

    return IncrementalityResult(
        revenue_on=round(avg_rev_on),                 # revenue trung bình/ngày khi ON
        revenue_off_baseline=round(avg_rev_off),      # revenue trung bình/ngày khi OFF
        spend_on=round(spend_on),
        iroas=iroas,
        organic_revenue_on=round(organic_rev_on),
        organic_revenue_off=round(organic_rev_off),
        cannibalization_pct=cannibalization_pct,
        confidence_note=CONFIDENCE_NOTE,
    )
