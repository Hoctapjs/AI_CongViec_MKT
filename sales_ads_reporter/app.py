"""AI Sales & Google Ads Reporter — Streamlit entrypoint.

Chạy:  streamlit run app.py
Các trang nằm trong thư mục pages/ (Streamlit tự nạp).
"""
import streamlit as st

from core.config import get_settings

st.set_page_config(
    page_title="AI Sales & Ads Reporter",
    page_icon="📊",
    layout="wide",
)

# Khởi tạo settings trong session (token nhập mỗi phiên, không ghi đĩa)
settings = get_settings(st.session_state)

st.title("📊 AI Sales & Google Ads Reporter")
st.caption("Báo cáo tự động sales & hiệu quả Google Ads cho Shopify — so sánh ON vs OFF.")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Bắt đầu")
    st.markdown(
        """
        1. **⚙️ Config** — nhập token Shopify / Google Ads / Claude + mốc ON/OFF
        2. **📈 Dashboard** — xem KPI & chart
        3. **📝 Report** — báo cáo LLM + đề xuất scale/hold/cut
        4. **🕘 History** — lịch sử các lần chạy
        """
    )
with col2:
    st.subheader("Trạng thái")
    st.write("Chế độ dữ liệu:", "🧪 **Mock**" if settings.use_mock else "🔌 **Real API**")
    st.write("Shopify:", "✅" if settings.shopify.is_ready() else "⬜ chưa cấu hình")
    st.write("Google Ads:", "✅" if settings.google_ads.is_ready() else "⬜ chưa cấu hình")
    st.write("Claude:", "✅" if settings.llm.is_ready() else "⬜ chưa cấu hình")

st.info(
    "Giai đoạn hiện tại chạy bằng **mock data** — có thể xem full luồng "
    "trước khi cắm token thật.",
    icon="🧪",
)
