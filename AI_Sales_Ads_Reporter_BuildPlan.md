# Build Plan — AI Sales & Google Ads Reporter (Streamlit)

> Kế hoạch xây dựng chi tiết. Cập nhật: 2026-07-23
> Xem thêm bối cảnh bài toán: [AI_Sales_Ads_Reporter_KeHoach.md](AI_Sales_Ads_Reporter_KeHoach.md)

## 0. Quyết định đã chốt cho giai đoạn build

| Yếu tố | Quyết định | Hệ quả kỹ thuật |
|---|---|---|
| UI | **Full dashboard Streamlit** | Config + chart tương tác + báo cáo LLM + lịch sử |
| Lưu token | **Nhập trực tiếp trên UI mỗi phiên** | Giữ trong `st.session_state`, không ghi đĩa |
| Data | **Mock trước** | Dựng mock CSV chạy full luồng, cắm token thật sau |

### ⚠️ Lưu ý mâu thuẫn cần xử lý
"Nhập token mỗi phiên" **xung đột** với "scheduler tự động chạy nền" (không ai gõ token lúc 2h sáng).
→ **Giai đoạn 1–4**: chỉ làm dashboard chạy tay, token trong `session_state`. OK.
→ **Giai đoạn 5 (scheduler)**: sẽ cần cơ chế lưu token bền (`.env` mã hoá / OS keyring / secrets.toml).
   Sẽ hỏi lại bạn khi tới bước đó. Hiện KHÔNG chặn tiến độ.

## 1. Cấu trúc dự án

```
sales_ads_reporter/
├── app.py                      # Streamlit entrypoint (multi-page router)
├── pages/
│   ├── 1_Config.py             # nhập token, chọn shop, mốc ON/OFF, khoảng ngày
│   ├── 2_Dashboard.py          # KPI cards + chart tương tác
│   ├── 3_Report.py             # báo cáo LLM (narrative + đề xuất)
│   └── 4_History.py            # lịch sử các lần chạy
├── core/
│   ├── config.py               # dataclass Settings, đọc từ session_state
│   ├── secrets.py              # quản lý token trong session (chưa ghi đĩa)
│   └── models.py               # dataclass cho metrics (typed)
├── extract/
│   ├── base.py                 # interface Extractor (đổi mock <-> real dễ)
│   ├── shopify.py              # real Shopify Admin API (skeleton, TODO)
│   ├── google_ads.py           # real Google Ads API (skeleton, TODO)
│   └── mock.py                 # sinh mock orders/sessions/ads (LÀM TRƯỚC)
├── store/
│   └── db.py                   # SQLite: raw + daily aggregates + run history
├── analyze/
│   ├── revenue.py              # revenue tuần/tháng, theo nhóm SP
│   ├── unit_economics.py       # AOV, revenue/session
│   ├── ads.py                  # spend, ROAS, CPA, biến động
│   └── incrementality.py       # ON vs OFF, iROAS, cannibalization ← LÕI
├── report/
│   ├── narrate.py              # gọi Claude API với JSON số đã tính
│   └── prompt.py               # template prompt + schema output
├── data/
│   └── mock/                   # CSV mock (orders, sessions, ads_daily)
├── requirements.txt
└── README.md
```

**Nguyên tắc thiết kế:** `extract/base.py` định nghĩa interface chung → mock và real
implement cùng interface → đổi qua lại chỉ bằng 1 flag, không sửa analyze/report.

## 2. Các FIELD cần nhập trên UI (trang Config)

### 2.1. Shopify
| Field | Kiểu | Ghi chú |
|---|---|---|
| Shop domain | text | vd `my-shop.myshopify.com` |
| Admin API access token | password | `shpat_...` |
| API version | select | vd `2024-10` |

### 2.2. Google Ads
| Field | Kiểu | Ghi chú |
|---|---|---|
| Developer token | password | |
| Client ID | text | OAuth |
| Client secret | password | OAuth |
| Refresh token | password | OAuth |
| Customer ID | text | vd `123-456-7890` |
| Login customer ID (MCC) | text | optional |

### 2.3. LLM (Claude API)
| Field | Kiểu | Ghi chú |
|---|---|---|
| Anthropic API key | password | `sk-ant-...` |
| Model | select | mặc định model Claude mới nhất |

### 2.4. Phân tích
| Field | Kiểu | Ghi chú |
|---|---|---|
| Khoảng ngày | date range | kỳ báo cáo |
| Granularity | select | tuần / tháng |
| Mốc ON/OFF | editable table | bảng `ad_periods`: start, end, status (ON/OFF), note |
| Product grouping | select/upload | theo product_type / collection / mapping tự nhập |
| Ngưỡng khuyến nghị | number | vd iROAS scale > 3, cut < 1 |

### 2.5. Nút hành động
- **Test connection** (từng nguồn) — validate token trước khi chạy.
- **Run analysis** — chạy full pipeline, lưu vào history.
- **Toggle: dùng Mock data** — bật/tắt mock (mặc định ON ở giai đoạn này).

## 3. Data model (mock CSV — giai đoạn 1)

**`data/mock/orders.csv`**
`order_id, created_at, total_price, currency, source (paid/organic/direct), line_items_json`

**`data/mock/sessions.csv`**
`date, source, sessions`

**`data/mock/ads_daily.csv`**
`date, campaign, cost, clicks, impressions, conversions, conversion_value`

**`data/mock/ad_periods.csv`**
`start_date, end_date, status (ON/OFF), note`

> Mock generator sinh dữ liệu ~90 ngày, có sẵn xen kẽ giai đoạn ON/OFF + nhiễu mùa vụ
> để test incrementality cho ra kết quả có ý nghĩa.

## 4. Metrics — công thức (code tính, LLM KHÔNG tính)

- Revenue trend: tổng `total_price` theo tuần/tháng, % thay đổi kỳ trước.
- Revenue theo nhóm SP: parse `line_items` → group → tăng/giảm.
- **AOV** = revenue / số đơn.
- **Revenue per session** = revenue / sessions.
- **ROAS** = conversion_value / cost.
- **CPA** = cost / conversions.
- **iROAS** = (revenue_ON − revenue_baseline_OFF) / spend_ON.
- **Cannibalization check**: so sánh organic revenue giữa ON vs OFF.
  Nếu organic giảm khi bật Ads → paid đang ăn mòn organic.
- Mọi metric xuất ra 1 **JSON typed** (core/models.py) → truyền cho LLM.

## 5. Lộ trình build (milestones)

- [ ] **M1 — Scaffold**: cấu trúc thư mục, `requirements.txt`, `app.py` chạy được, router 4 trang.
- [ ] **M2 — Mock data**: `extract/mock.py` + CSV sinh sẵn + `store/db.py` nạp vào SQLite.
- [ ] **M3 — Config UI**: trang Config với đủ field mục 2, lưu `session_state`, nút Test/Run.
- [ ] **M4 — Analyze**: 4 module analyze, xuất JSON metrics, unit test số khớp mock.
- [ ] **M5 — Dashboard**: KPI cards + chart (revenue trend, ROAS, ON/OFF overlay).
- [ ] **M6 — LLM report**: narrate + prompt, hiển thị báo cáo + đề xuất scale/hold/cut.
- [ ] **M7 — History**: lưu & xem lại các lần chạy.
- [ ] **M8 — Real extractors**: implement Shopify + Google Ads thật (khi có token).
- [ ] **M9 — Scheduler**: (cần giải quyết vấn đề lưu token — xem mục ⚠️).

## 6. requirements.txt (dự kiến)

```
streamlit
pandas
plotly
sqlalchemy            # hoặc dùng sqlite3 thuần
anthropic             # Claude API
ShopifyAPI            # hoặc requests thuần
google-ads            # Google Ads API client
python-dotenv
pydantic              # typed models
```

## 7. Bước tiếp theo ngay

Bắt đầu từ **M1 + M2 + M3**: scaffold + mock data + Config UI → có app chạy được end-to-end
với dữ liệu giả trong buổi làm đầu tiên. Sau đó M4–M6 cho ra báo cáo thật sự.
```

