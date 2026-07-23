"""Typed data models cho toàn pipeline.

Nguyên tắc: mọi metric do CODE tính ra được đóng gói vào các model ở đây,
rồi mới truyền sang LLM. LLM chỉ đọc, không tính.
"""
from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field

TrafficSource = Literal["paid", "organic", "direct", "other"]
Granularity = Literal["weekly", "monthly"]
AdStatus = Literal["ON", "OFF"]
Recommendation = Literal["scale", "hold", "cut"]


# ---------- Cấu hình mốc ON/OFF ----------
class AdPeriod(BaseModel):
    start_date: date
    end_date: date
    status: AdStatus
    note: str = ""


# ---------- Metrics đầu ra (code tính) ----------
class RevenuePoint(BaseModel):
    period: str                      # vd "2026-W28" hoặc "2026-07"
    revenue: float
    orders: int
    sessions: int
    aov: float                       # revenue / orders
    revenue_per_session: float       # revenue / sessions
    pct_change_vs_prev: Optional[float] = None


class ProductGroupTrend(BaseModel):
    group: str
    revenue_current: float
    revenue_previous: float
    pct_change: Optional[float] = None
    direction: Literal["up", "down", "flat"]


class AdsPoint(BaseModel):
    period: str
    cost: float
    clicks: int
    impressions: int
    conversions: float
    conversion_value: float
    roas: Optional[float] = None     # conversion_value / cost
    cpa: Optional[float] = None      # cost / conversions


class IncrementalityResult(BaseModel):
    revenue_on: float
    revenue_off_baseline: float
    spend_on: float
    iroas: Optional[float] = None    # (rev_on - rev_off_baseline) / spend_on
    organic_revenue_on: float
    organic_revenue_off: float
    cannibalization_pct: Optional[float] = None  # organic giảm bao nhiêu % khi ON
    confidence_note: str = ""        # ghi rõ đây là quasi-experiment


class MetricsBundle(BaseModel):
    """Gói toàn bộ số liệu đã tính — đây là input cho LLM."""
    date_range: tuple[date, date]
    granularity: Granularity
    revenue_series: list[RevenuePoint] = Field(default_factory=list)
    product_trends: list[ProductGroupTrend] = Field(default_factory=list)
    ads_series: list[AdsPoint] = Field(default_factory=list)
    incrementality: Optional[IncrementalityResult] = None


# ---------- Đầu ra LLM ----------
class ReportOutput(BaseModel):
    revenue_summary: str
    product_summary: str
    ads_summary: str
    recommendation: Recommendation
    rationale: str
    confidence: Literal["low", "medium", "high"]
