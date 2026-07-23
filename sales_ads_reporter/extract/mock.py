"""Mock extractor — sinh dữ liệu giả ~90 ngày, có xen kẽ giai đoạn ON/OFF + nhiễu mùa vụ.

Mục tiêu: chạy full luồng end-to-end và cho incrementality ra kết quả có ý nghĩa,
trước khi cắm token thật.
"""
from __future__ import annotations

import json
import math
import random
from datetime import date, datetime, timedelta

import pandas as pd

from extract.base import AdsExtractor, SalesExtractor

# Nhóm sản phẩm giả + giá trung bình
PRODUCT_GROUPS = {
    "Áo thun": 250_000,
    "Quần jeans": 550_000,
    "Giày": 900_000,
    "Phụ kiện": 150_000,
}

# Giai đoạn Ads: xen kẽ để đo được ON vs OFF (offset ngày kể từ start)
# (day_from, day_to, status)
AD_SCHEDULE = [
    (0, 20, "OFF"),
    (21, 50, "ON"),
    (51, 65, "OFF"),
    (66, 89, "ON"),
]


def _status_on(day_index: int) -> bool:
    for lo, hi, status in AD_SCHEDULE:
        if lo <= day_index <= hi:
            return status == "ON"
    return False


def _seasonal(day_index: int) -> float:
    """Nhiễu mùa vụ: dao động nhẹ theo tuần + xu hướng tăng nhẹ."""
    weekly = 1.0 + 0.15 * math.sin(day_index / 7 * 2 * math.pi)
    trend = 1.0 + day_index * 0.002
    return weekly * trend


class MockSalesExtractor(SalesExtractor):
    def __init__(self, days: int = 90, seed: int = 42):
        self.days = days
        self.seed = seed

    def _base_date(self, end: date) -> date:
        return end - timedelta(days=self.days - 1)

    def get_orders(self, start: date, end: date) -> pd.DataFrame:
        rng = random.Random(self.seed)
        rows = []
        base = self._base_date(end)
        oid = 1000
        for d in range(self.days):
            cur = base + timedelta(days=d)
            on = _status_on(d)
            season = _seasonal(d)
            # ON kéo thêm đơn PAID, nhưng ăn mòn một phần organic (cannibalization)
            organic_orders = max(0, int(rng.gauss(8, 2) * season * (0.85 if on else 1.0)))
            paid_orders = int(rng.gauss(9, 3) * season) if on else 0

            for _ in range(organic_orders):
                rows.append(self._make_order(rng, oid, cur, "organic"))
                oid += 1
            for _ in range(paid_orders):
                rows.append(self._make_order(rng, oid, cur, "paid"))
                oid += 1
        return pd.DataFrame(rows)

    def _make_order(self, rng, oid, cur: date, source: str) -> dict:
        n_items = rng.randint(1, 3)
        groups = rng.sample(list(PRODUCT_GROUPS.keys()), n_items)
        line_items = []
        total = 0.0
        for g in groups:
            qty = rng.randint(1, 2)
            price = PRODUCT_GROUPS[g] * rng.uniform(0.9, 1.2)
            line_items.append({"product_type": g, "quantity": qty, "price": round(price)})
            total += price * qty
        return {
            "order_id": oid,
            "created_at": datetime.combine(cur, datetime.min.time()).isoformat(),
            "total_price": round(total),
            "currency": "VND",
            "source": source,
            "line_items_json": json.dumps(line_items, ensure_ascii=False),
        }

    def get_sessions(self, start: date, end: date) -> pd.DataFrame:
        rng = random.Random(self.seed + 1)
        rows = []
        base = self._base_date(end)
        for d in range(self.days):
            cur = base + timedelta(days=d)
            on = _status_on(d)
            season = _seasonal(d)
            organic = max(0, int(rng.gauss(300, 40) * season * (0.9 if on else 1.0)))
            paid = int(rng.gauss(400, 60) * season) if on else 0
            direct = max(0, int(rng.gauss(120, 20) * season))
            rows.append({"date": cur.isoformat(), "source": "organic", "sessions": organic})
            rows.append({"date": cur.isoformat(), "source": "paid", "sessions": paid})
            rows.append({"date": cur.isoformat(), "source": "direct", "sessions": direct})
        return pd.DataFrame(rows)

    def check_connection(self) -> tuple[bool, str]:
        return True, "Mock sales OK"


class MockAdsExtractor(AdsExtractor):
    def __init__(self, days: int = 90, seed: int = 7):
        self.days = days
        self.seed = seed

    def get_ads_daily(self, start: date, end: date) -> pd.DataFrame:
        rng = random.Random(self.seed)
        rows = []
        base = end - timedelta(days=self.days - 1)
        for d in range(self.days):
            cur = base + timedelta(days=d)
            if not _status_on(d):
                continue  # OFF -> không có chi tiêu
            season = _seasonal(d)
            cost = round(rng.gauss(2_000_000, 300_000) * season)
            clicks = int(rng.gauss(400, 60) * season)
            impressions = int(clicks * rng.uniform(8, 14))
            conversions = round(rng.gauss(9, 3) * season, 1)
            conversion_value = round(conversions * rng.uniform(400_000, 700_000))
            rows.append({
                "date": cur.isoformat(),
                "campaign": "Search - Brand + Generic",
                "cost": max(0, cost),
                "clicks": max(0, clicks),
                "impressions": max(0, impressions),
                "conversions": max(0.0, conversions),
                "conversion_value": max(0, conversion_value),
            })
        return pd.DataFrame(rows)

    def check_connection(self) -> tuple[bool, str]:
        return True, "Mock ads OK"


def get_mock_ad_periods(end: date, days: int = 90) -> pd.DataFrame:
    base = end - timedelta(days=days - 1)
    rows = []
    for lo, hi, status in AD_SCHEDULE:
        rows.append({
            "start_date": (base + timedelta(days=lo)).isoformat(),
            "end_date": (base + timedelta(days=hi)).isoformat(),
            "status": status,
            "note": "mock schedule",
        })
    return pd.DataFrame(rows)
