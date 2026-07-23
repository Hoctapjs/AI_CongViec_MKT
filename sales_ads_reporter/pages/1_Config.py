"""Trang Config — nhập token, cấu hình phân tích, mốc ON/OFF, và chạy pipeline extract."""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core.config import get_settings, LLM_MODELS
from core.models import AdPeriod
from extract.base import test_connection
from extract.mock import MockAdsExtractor, MockSalesExtractor
from extract.pipeline import load_all_to_db
from analyze.pipeline import build_metrics

st.set_page_config(page_title="Config", page_icon="⚙️", layout="wide")
st.title("⚙️ Cấu hình")

settings = get_settings(st.session_state)

# ---------- Chế độ dữ liệu ----------
settings.use_mock = st.toggle(
    "🧪 Dùng Mock data",
    value=settings.use_mock,
    help="Bật để chạy thử với dữ liệu giả. Tắt khi đã có token thật (M8).",
)
st.divider()

# ---------- Token ----------
tab_shopify, tab_ads, tab_llm = st.tabs(["🛍️ Shopify", "📣 Google Ads", "🤖 Claude"])

with tab_shopify:
    c = settings.shopify
    c.shop_domain = st.text_input("Shop domain", c.shop_domain, placeholder="my-shop.myshopify.com")
    c.access_token = st.text_input("Admin API access token", c.access_token, type="password",
                                   placeholder="shpat_...")
    c.api_version = st.text_input("API version", c.api_version)

with tab_ads:
    c = settings.google_ads
    c.developer_token = st.text_input("Developer token", c.developer_token, type="password")
    col1, col2 = st.columns(2)
    with col1:
        c.client_id = st.text_input("Client ID", c.client_id)
        c.refresh_token = st.text_input("Refresh token", c.refresh_token, type="password")
        c.customer_id = st.text_input("Customer ID", c.customer_id, placeholder="123-456-7890")
    with col2:
        c.client_secret = st.text_input("Client secret", c.client_secret, type="password")
        c.login_customer_id = st.text_input("Login customer ID (MCC, optional)", c.login_customer_id)

with tab_llm:
    c = settings.llm
    c.api_key = st.text_input("Anthropic API key", c.api_key, type="password", placeholder="sk-ant-...")
    labels = list(LLM_MODELS.keys())
    ids = list(LLM_MODELS.values())
    cur_idx = ids.index(c.model) if c.model in ids else 0
    chosen_label = st.selectbox("Model", labels, index=cur_idx)
    c.model = LLM_MODELS[chosen_label]
    st.caption(f"Model ID: `{c.model}`")

st.divider()

# ---------- Cấu hình phân tích ----------
st.subheader("Phân tích")
a = settings.analysis
today = date.today()
default_start = a.start_date or (today - timedelta(days=89))
default_end = a.end_date or today

col1, col2, col3 = st.columns(3)
with col1:
    a.start_date = st.date_input("Từ ngày", default_start)
with col2:
    a.end_date = st.date_input("Đến ngày", default_end)
with col3:
    a.granularity = st.selectbox("Granularity", ["weekly", "monthly"],
                                 index=0 if a.granularity == "weekly" else 1)

col1, col2, col3 = st.columns(3)
with col1:
    a.product_grouping = st.selectbox("Nhóm sản phẩm theo",
                                      ["product_type", "collection", "custom"],
                                      index=["product_type", "collection", "custom"].index(a.product_grouping))
with col2:
    a.scale_threshold = st.number_input("Ngưỡng iROAS để SCALE (>)", value=float(a.scale_threshold), step=0.5)
with col3:
    a.cut_threshold = st.number_input("Ngưỡng iROAS để CUT (<)", value=float(a.cut_threshold), step=0.5)

# ---------- Bảng mốc ON/OFF ----------
st.subheader("Mốc ON/OFF Google Ads")
st.caption("Ở chế độ mock, mốc được sinh tự động. Nhập tay khi dùng data thật.")
if a.ad_periods:
    periods_df = pd.DataFrame([p.model_dump() for p in a.ad_periods])
else:
    periods_df = pd.DataFrame(columns=["start_date", "end_date", "status", "note"])

edited = st.data_editor(
    periods_df,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "status": st.column_config.SelectboxColumn("status", options=["ON", "OFF"]),
        "start_date": st.column_config.DateColumn("start_date"),
        "end_date": st.column_config.DateColumn("end_date"),
    },
    key="ad_periods_editor",
)
# đồng bộ lại về settings
new_periods = []
for _, row in edited.iterrows():
    if pd.notna(row.get("start_date")) and pd.notna(row.get("end_date")) and row.get("status"):
        new_periods.append(AdPeriod(
            start_date=pd.to_datetime(row["start_date"]).date(),
            end_date=pd.to_datetime(row["end_date"]).date(),
            status=row["status"],
            note=str(row.get("note") or ""),
        ))
a.ad_periods = new_periods

st.divider()

# ---------- Hành động ----------
col1, col2 = st.columns(2)
with col1:
    if st.button("🔌 Test connection", use_container_width=True):
        if settings.use_mock:
            ok_s, msg_s = test_connection(MockSalesExtractor())
            ok_a, msg_a = test_connection(MockAdsExtractor())
            st.success(f"Sales: {msg_s} | Ads: {msg_a}")
        else:
            st.warning("Real extractors chưa implement (M8). Bật Mock để test luồng.")

with col2:
    if st.button("▶️ Run analysis (extract → DB)", type="primary", use_container_width=True):
        if not a.start_date or not a.end_date or a.start_date > a.end_date:
            st.error("Khoảng ngày không hợp lệ.")
        else:
            try:
                with st.spinner("Đang kéo dữ liệu & tính metrics..."):
                    counts = load_all_to_db(settings, a.start_date, a.end_date)
                    metrics = build_metrics(a.start_date, a.end_date, a.granularity, a)
                st.session_state["metrics"] = metrics
                inc = metrics.incrementality
                iroas_txt = f"iROAS={inc.iroas}" if inc and inc.iroas is not None else "iROAS=n/a"
                st.success(
                    f"Đã nạp {counts} & tính xong metrics ({iroas_txt}). "
                    "Sang trang 📈 Dashboard / 📝 Report để xem."
                )
            except NotImplementedError as e:
                st.error(str(e))
