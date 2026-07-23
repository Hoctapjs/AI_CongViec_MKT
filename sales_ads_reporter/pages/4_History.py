"""Trang History — lịch sử các lần chạy + xem lại chi tiết."""
import streamlit as st

from store import db

st.set_page_config(page_title="History", page_icon="🕘", layout="wide")
st.title("🕘 Lịch sử chạy")

db.init_db()
runs = db.load_runs()
if runs.empty:
    st.info("Chưa có lần chạy nào được lưu. Sinh báo cáo ở trang 📝 Report để lưu lại.", icon="ℹ️")
    st.stop()

runs_display = runs.copy()
runs_display["mode"] = runs_display["used_mock"].map({1: "🧪 mock", 0: "🔌 real"})
st.dataframe(
    runs_display[["id", "run_at", "start_date", "end_date", "granularity", "mode"]],
    use_container_width=True, hide_index=True,
)

run_id = st.selectbox("Xem chi tiết run:", runs["id"].tolist())
if run_id:
    detail = db.load_run_detail(int(run_id))
    if detail and detail.get("report_json"):
        r = detail["report_json"]
        rec = r.get("recommendation", "?")
        icon = {"scale": "🟢", "hold": "🟡", "cut": "🔴"}.get(rec, "⚪")
        st.header(f"{icon} Khuyến nghị: {rec.upper()} (tin cậy: {r.get('confidence','?')})")
        st.subheader("💰 Doanh thu"); st.write(r.get("revenue_summary", ""))
        st.subheader("📦 Nhóm sản phẩm"); st.write(r.get("product_summary", ""))
        st.subheader("📣 Google Ads & Incrementality"); st.write(r.get("ads_summary", ""))
        st.subheader("🧭 Lý do"); st.write(r.get("rationale", ""))
    else:
        st.info("Run này chưa có báo cáo LLM (chỉ có metrics).", icon="ℹ️")
