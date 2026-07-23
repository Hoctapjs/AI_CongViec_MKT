"""Gọi Claude API để sinh báo cáo từ MetricsBundle.

Dùng structured outputs (output_config.format) để đảm bảo output đúng schema ReportOutput —
không dùng prefill (đã bị bỏ trên Opus 4.8).
"""
from __future__ import annotations

import json

import anthropic

from core.models import MetricsBundle, ReportOutput
from report.prompt import REPORT_SCHEMA, SYSTEM_PROMPT, build_user_prompt


def generate_report(
    metrics: MetricsBundle,
    api_key: str,
    model: str,
    scale_threshold: float,
    cut_threshold: float,
) -> ReportOutput:
    client = anthropic.Anthropic(api_key=api_key)

    kwargs = dict(
        model=model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": build_user_prompt(metrics, scale_threshold, cut_threshold),
        }],
        output_config={"format": {"type": "json_schema", "schema": REPORT_SCHEMA}},
    )
    # Adaptive thinking chỉ hỗ trợ trên Opus 4.6+/Sonnet 5/Fable — KHÔNG có trên Haiku 4.5.
    if not model.startswith("claude-haiku"):
        kwargs["thinking"] = {"type": "adaptive"}

    response = client.messages.create(**kwargs)

    # output_config.format đảm bảo block text đầu tiên là JSON hợp lệ
    text = next(b.text for b in response.content if b.type == "text")
    data = json.loads(text)
    return ReportOutput(**data)
