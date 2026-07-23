"""Trang Dashboard — KPI cards + charts từ MetricsBundle trong session."""
import streamlit as st

from core.config import get_settings
from core.models import AdPeriod
from report import charts
from store import db

st.set_page_config(page_title="Dashboard", page_icon="📈", layout="wide")
st.title("📈 Dashboard")

metrics = st.session_state.get("metrics")
if metrics is None:
    st.info("Chưa có dữ liệu. Sang trang ⚙️ Config và bấm **Run analysis** trước.", icon="ℹ️")
    st.stop()

settings = get_settings(st.session_state)

# ad_periods để vẽ overlay
a = settings.analysis
if a.ad_periods:
    periods = a.ad_periods
else:
    df = db.load_raw("ad_periods")
    periods = [
        AdPeriod(start_date=__import__("pandas").to_datetime(r["start_date"]).date(),
                 end_date=__import__("pandas").to_datetime(r["end_date"]).date(),
                 status=r["status"], note=str(r.get("note") or ""))
        for _, r in df.iterrows()
    ] if not df.empty else []

rev = metrics.revenue_series
ads = metrics.ads_series
inc = metrics.incrementality


def fmt(n) -> str:
    return f"{n:,.0f}" if n is not None else "—"


# ---------- KPI cards ----------
st.subheader("Tổng quan kỳ")
total_rev = sum(p.revenue for p in rev)
total_orders = sum(p.orders for p in rev)
total_spend = sum(p.cost for p in ads)
avg_aov = total_rev / total_orders if total_orders else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Tổng doanh thu", fmt(total_rev))
c2.metric("Số đơn", fmt(total_orders))
c3.metric("AOV trung bình", fmt(avg_aov))
c4.metric("Tổng chi Ads", fmt(total_spend))

if inc:
    st.subheader("Incrementality (Ads có tạo tăng trưởng thực?)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("iROAS", f"{inc.iroas}" if inc.iroas is not None else "—",
              help="Incremental ROAS: lift doanh thu do Ads / spend. >1 là có lời incremental.")
    c2.metric("Revenue/ngày khi ON", fmt(inc.revenue_on))
    c3.metric("Baseline OFF/ngày", fmt(inc.revenue_off_baseline))
    c4.metric("Cannibalization organic", f"{inc.cannibalization_pct}%"
              if inc.cannibalization_pct is not None else "—",
              help="Organic bị ăn mòn bao nhiêu khi bật Ads. Càng thấp càng tốt.")
    st.caption(f"⚠️ {inc.confidence_note}")

st.divider()

# ---------- Charts ----------
st.subheader("Doanh thu")
st.plotly_chart(charts.revenue_trend_chart(rev, periods), use_container_width=True)
col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(charts.aov_session_chart(rev), use_container_width=True)
with col2:
    st.plotly_chart(charts.rev_per_session_chart(rev), use_container_width=True)

# ---------- Product trends ----------
st.subheader("Nhóm sản phẩm tăng/giảm")
for t in metrics.product_trends:
    icon = {"up": "🟢 ▲", "down": "🔴 ▼", "flat": "⚪ ="}[t.direction]
    chg = f"{t.pct_change:+.1f}%" if t.pct_change is not None else "n/a"
    st.write(f"{icon} **{t.group}**: {fmt(t.revenue_previous)} → {fmt(t.revenue_current)} ({chg})")

st.divider()

# ---------- Ads ----------
if ads:
    st.subheader("Google Ads")
    st.plotly_chart(charts.roas_chart(ads, periods), use_container_width=True)
    st.plotly_chart(charts.spend_chart(ads), use_container_width=True)
