"""Trang Report — sinh & hiển thị báo cáo LLM + đề xuất scale/hold/cut."""
import streamlit as st

from core.config import get_settings
from report.narrate import generate_report
from store import db

st.set_page_config(page_title="Report", page_icon="📝", layout="wide")
st.title("📝 Báo cáo AI")

settings = get_settings(st.session_state)
metrics = st.session_state.get("metrics")

if metrics is None:
    st.info("Chưa có dữ liệu. Sang trang ⚙️ Config và bấm **Run analysis** trước.", icon="ℹ️")
    st.stop()

if not settings.llm.is_ready():
    st.warning("Chưa nhập Anthropic API key. Sang trang ⚙️ Config → tab 🤖 Claude.", icon="🔑")

a = settings.analysis

if st.button("🤖 Sinh báo cáo", type="primary", disabled=not settings.llm.is_ready()):
    try:
        with st.spinner("Claude đang phân tích & viết báo cáo..."):
            report = generate_report(
                metrics=metrics,
                api_key=settings.llm.api_key,
                model=settings.llm.model,
                scale_threshold=a.scale_threshold,
                cut_threshold=a.cut_threshold,
            )
        st.session_state["report"] = report
        # lưu vào history
        db.init_db()
        db.save_run(
            start=a.start_date, end=a.end_date, granularity=a.granularity,
            used_mock=settings.use_mock,
            metrics_json=metrics.model_dump_json(),
            report_json=report.model_dump_json(),
        )
    except Exception as e:
        st.error(f"Lỗi khi gọi Claude API: {e}")

report = st.session_state.get("report")
if report:
    rec_style = {"scale": ("🟢", "SCALE — tăng ngân sách"),
                 "hold": ("🟡", "HOLD — giữ nguyên"),
                 "cut": ("🔴", "CUT — giảm ngân sách")}
    icon, label = rec_style[report.recommendation]
    st.header(f"{icon} Khuyến nghị: {label}")
    st.caption(f"Độ tin cậy: **{report.confidence}**")

    st.subheader("💰 Doanh thu")
    st.write(report.revenue_summary)
    st.subheader("📦 Nhóm sản phẩm")
    st.write(report.product_summary)
    st.subheader("📣 Google Ads & Incrementality")
    st.write(report.ads_summary)
    st.subheader("🧭 Lý do khuyến nghị")
    st.write(report.rationale)
