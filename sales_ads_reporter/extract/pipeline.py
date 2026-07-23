"""Orchestrate extract → store. Chọn mock hay real dựa trên Settings.

Real extractor (Shopify/Google Ads) sẽ implement ở M8; hiện raise NotImplementedError
để rõ ràng thay vì fail âm thầm.
"""
from __future__ import annotations

from datetime import date

from core.config import Settings
from extract.mock import (
    MockAdsExtractor,
    MockSalesExtractor,
    get_mock_ad_periods,
)
from store import db


def _build_extractors(settings: Settings):
    if settings.use_mock:
        return MockSalesExtractor(), MockAdsExtractor()
    # M8: from extract.shopify import ShopifySalesExtractor ...
    raise NotImplementedError(
        "Real extractors chưa được implement (M8). Bật 'Dùng Mock data' để chạy thử."
    )


def load_all_to_db(settings: Settings, start: date, end: date) -> dict:
    """Kéo toàn bộ nguồn về và ghi vào SQLite. Trả về số dòng mỗi bảng."""
    db.init_db()
    sales, ads = _build_extractors(settings)

    orders = sales.get_orders(start, end)
    sessions = sales.get_sessions(start, end)
    ads_daily = ads.get_ads_daily(start, end)

    db.save_raw("orders", orders)
    db.save_raw("sessions", sessions)
    db.save_raw("ads_daily", ads_daily)

    # ad_periods: mock sinh sẵn; real sẽ lấy từ cấu hình người dùng (analysis.ad_periods)
    if settings.use_mock:
        db.save_raw("ad_periods", get_mock_ad_periods(end))

    return {
        "orders": len(orders),
        "sessions": len(sessions),
        "ads_daily": len(ads_daily),
    }
