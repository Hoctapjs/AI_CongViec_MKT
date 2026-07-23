"""Chart builders (Plotly) cho Dashboard.

Nguyên tắc dataviz: một trục y mỗi chart (không dual-axis), màu categorical thứ tự
cố định, ON/OFF overlay bằng vùng shading, marks rõ ràng, có hover.
"""
from __future__ import annotations

import plotly.graph_objects as go

from core.models import AdPeriod, AdsPoint, RevenuePoint

# Palette categorical thứ tự cố định (gán theo entity, không cycle)
COLORS = {
    "revenue": "#3b6fd4",
    "aov": "#e07b39",
    "rev_per_session": "#2e9e83",
    "roas": "#8b5cf6",
    "cost": "#d4453b",
}
ON_SHADE = "rgba(59, 111, 212, 0.08)"


def _add_onoff_bands(fig: go.Figure, periods: list[AdPeriod]) -> None:
    """Tô nền các giai đoạn ON để mắt thấy ngay ON vs OFF."""
    for p in periods:
        if p.status == "ON":
            fig.add_vrect(
                x0=str(p.start_date), x1=str(p.end_date),
                fillcolor=ON_SHADE, line_width=0, layer="below",
            )


def _base_layout(fig: go.Figure, title: str, y_title: str) -> go.Figure:
    fig.update_layout(
        title=title,
        yaxis_title=y_title,
        template="plotly_white",
        height=340,
        margin=dict(l=10, r=10, t=50, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    fig.update_yaxes(rangemode="tozero")
    return fig


def revenue_trend_chart(points: list[RevenuePoint], periods: list[AdPeriod]) -> go.Figure:
    fig = go.Figure()
    x = [p.period for p in points]
    fig.add_trace(go.Scatter(
        x=x, y=[p.revenue for p in points], name="Revenue",
        mode="lines+markers", line=dict(color=COLORS["revenue"], width=2),
        marker=dict(size=8),
    ))
    _add_onoff_bands(fig, periods)
    return _base_layout(fig, "Doanh thu theo kỳ (vùng xanh = Ads ON)", "Revenue")


def aov_session_chart(points: list[RevenuePoint]) -> go.Figure:
    """AOV và revenue/session — cùng đơn vị tiền/đơn vị, nhưng scale khác nhau xa.
    Theo nguyên tắc: KHÔNG dual-axis. Tách 2 chart nhỏ."""
    x = [p.period for p in points]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=[p.aov for p in points], name="AOV",
        mode="lines+markers", line=dict(color=COLORS["aov"], width=2), marker=dict(size=8),
    ))
    return _base_layout(fig, "AOV (giá trị đơn trung bình)", "AOV")


def rev_per_session_chart(points: list[RevenuePoint]) -> go.Figure:
    x = [p.period for p in points]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=[p.revenue_per_session for p in points], name="Revenue / session",
        mode="lines+markers", line=dict(color=COLORS["rev_per_session"], width=2),
        marker=dict(size=8),
    ))
    return _base_layout(fig, "Revenue per session", "Rev / session")


def roas_chart(points: list[AdsPoint], periods: list[AdPeriod]) -> go.Figure:
    x = [p.period for p in points]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=[p.roas for p in points], name="ROAS",
        mode="lines+markers", line=dict(color=COLORS["roas"], width=2), marker=dict(size=8),
    ))
    fig.add_hline(y=1.0, line_dash="dash", line_color="gray",
                  annotation_text="ROAS = 1 (hoà vốn)")
    _add_onoff_bands(fig, periods)
    return _base_layout(fig, "ROAS theo kỳ", "ROAS")


def spend_chart(points: list[AdsPoint]) -> go.Figure:
    x = [p.period for p in points]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=x, y=[p.cost for p in points], name="Spend",
        marker_color=COLORS["cost"],
    ))
    return _base_layout(fig, "Chi tiêu Ads theo kỳ", "Spend")
