"""Prompt builder cho LLM. Nguyên tắc: LLM chỉ DIỄN GIẢI số đã tính, không tự tính.

Truyền MetricsBundle (đã serialize JSON) + yêu cầu output đúng schema ReportOutput.
"""
from __future__ import annotations

import json

from core.models import MetricsBundle

SYSTEM_PROMPT = """\
Bạn là chuyên gia phân tích e-commerce & performance marketing cho một shop Shopify.

Nhiệm vụ: đọc các CHỈ SỐ ĐÃ ĐƯỢC TÍNH SẴN (JSON) và viết báo cáo diễn giải + đề xuất \
ngân sách Google Ads. Toàn bộ con số đã được code tính chính xác — TUYỆT ĐỐI KHÔNG tự \
tính lại, không bịa số, không suy ra số không có trong dữ liệu. Chỉ diễn giải và kết luận.

Trọng tâm phân tích:
1. Xu hướng doanh thu theo kỳ (tăng/giảm, biến động mạnh ở đâu).
2. Nhóm sản phẩm nào tăng/giảm và ý nghĩa.
3. Hiệu quả Google Ads: ROAS, CPA, và đặc biệt là INCREMENTALITY.
   - iROAS đo tăng trưởng THỰC do Ads tạo ra (đã trừ baseline OFF).
   - cannibalization = % doanh thu organic bị ăn mòn khi bật Ads. Cao là xấu.
   - Nếu iROAS cao và cannibalization thấp → Ads tạo đơn thật, nên scale.
   - Nếu iROAS thấp hoặc cannibalization cao → Ads chỉ kéo traffic/ăn organic, nên cắt.

Về khuyến nghị (scale/hold/cut):
- So iROAS với ngưỡng do người dùng đặt (scale_threshold, cut_threshold).
- iROAS > scale_threshold VÀ cannibalization thấp → 'scale'.
- iROAS < cut_threshold HOẶC cannibalization cao → 'cut'.
- Ở giữa → 'hold'.
- LUÔN nêu rõ đây là quasi-experiment (ON/OFF), không phải RCT — nêu mức độ tin cậy.

Viết ngắn gọn, súc tích, bằng tiếng Việt, có số liệu cụ thể để hỗ trợ mỗi nhận định.
"""

REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "revenue_summary": {"type": "string", "description": "Tóm tắt xu hướng doanh thu, AOV, revenue/session"},
        "product_summary": {"type": "string", "description": "Nhóm SP nào tăng/giảm và ý nghĩa"},
        "ads_summary": {"type": "string", "description": "ROAS, CPA, và đánh giá incrementality (iROAS, cannibalization)"},
        "recommendation": {"type": "string", "enum": ["scale", "hold", "cut"]},
        "rationale": {"type": "string", "description": "Lý do định lượng cho khuyến nghị"},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["revenue_summary", "product_summary", "ads_summary",
                 "recommendation", "rationale", "confidence"],
    "additionalProperties": False,
}


def build_user_prompt(
    metrics: MetricsBundle,
    scale_threshold: float,
    cut_threshold: float,
) -> str:
    metrics_json = metrics.model_dump_json(indent=2)
    return (
        f"Ngưỡng khuyến nghị: scale nếu iROAS > {scale_threshold}, "
        f"cut nếu iROAS < {cut_threshold}.\n\n"
        f"Dữ liệu chỉ số đã tính sẵn (JSON):\n```json\n{metrics_json}\n```\n\n"
        "Hãy viết báo cáo diễn giải và khuyến nghị theo đúng cấu trúc yêu cầu."
    )
