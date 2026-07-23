"""Interface chung cho extractor. Mock và real cùng implement để đổi qua lại dễ."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

import pandas as pd


class SalesExtractor(ABC):
    """Nguồn dữ liệu bán hàng (Shopify)."""

    @abstractmethod
    def get_orders(self, start: date, end: date) -> pd.DataFrame:
        """Trả về: order_id, created_at, total_price, currency, source, line_items_json."""

    @abstractmethod
    def get_sessions(self, start: date, end: date) -> pd.DataFrame:
        """Trả về: date, source, sessions."""


class AdsExtractor(ABC):
    """Nguồn dữ liệu quảng cáo (Google Ads)."""

    @abstractmethod
    def get_ads_daily(self, start: date, end: date) -> pd.DataFrame:
        """Trả về: date, campaign, cost, clicks, impressions, conversions, conversion_value."""


def test_connection(extractor) -> tuple[bool, str]:
    """Kiểm tra kết nối nhanh. Real extractor override; mock luôn OK."""
    checker = getattr(extractor, "check_connection", None)
    if callable(checker):
        return checker()
    return True, "OK"
