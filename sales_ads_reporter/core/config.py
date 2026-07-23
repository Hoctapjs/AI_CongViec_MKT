"""Cấu hình runtime — đọc từ Streamlit session_state.

Token nhập trên UI mỗi phiên, giữ trong session_state, KHÔNG ghi đĩa (giai đoạn hiện tại).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from core.models import AdPeriod, Granularity


@dataclass
class ShopifyCreds:
    shop_domain: str = ""
    access_token: str = ""
    api_version: str = "2024-10"

    def is_ready(self) -> bool:
        return bool(self.shop_domain and self.access_token)


@dataclass
class GoogleAdsCreds:
    developer_token: str = ""
    client_id: str = ""
    client_secret: str = ""
    refresh_token: str = ""
    customer_id: str = ""
    login_customer_id: str = ""

    def is_ready(self) -> bool:
        return bool(
            self.developer_token
            and self.client_id
            and self.client_secret
            and self.refresh_token
            and self.customer_id
        )


# Các model cho phép chọn (label -> model id)
LLM_MODELS = {
    "Haiku 4.5 (nhanh, rẻ)": "claude-haiku-4-5",
    "Opus 4.8 (mạnh nhất)": "claude-opus-4-8",
}


@dataclass
class LLMCreds:
    api_key: str = ""
    model: str = "claude-haiku-4-5"  # mặc định Haiku

    def is_ready(self) -> bool:
        return bool(self.api_key)


@dataclass
class AnalysisConfig:
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    granularity: Granularity = "weekly"
    ad_periods: list[AdPeriod] = field(default_factory=list)
    product_grouping: str = "product_type"   # product_type | collection | custom
    scale_threshold: float = 3.0             # iROAS > ngưỡng => gợi ý scale
    cut_threshold: float = 1.0               # iROAS < ngưỡng => gợi ý cut


@dataclass
class Settings:
    shopify: ShopifyCreds = field(default_factory=ShopifyCreds)
    google_ads: GoogleAdsCreds = field(default_factory=GoogleAdsCreds)
    llm: LLMCreds = field(default_factory=LLMCreds)
    analysis: AnalysisConfig = field(default_factory=AnalysisConfig)
    use_mock: bool = True                    # M1–M7 mặc định True


SESSION_KEY = "settings"


def get_settings(session_state) -> Settings:
    """Lấy Settings từ st.session_state, khởi tạo nếu chưa có."""
    if SESSION_KEY not in session_state:
        session_state[SESSION_KEY] = Settings()
    return session_state[SESSION_KEY]
