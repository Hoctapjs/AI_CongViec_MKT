# AI Tự Động Báo Cáo Sales & Google Ads Performance (Shopify)

> Tài liệu kế hoạch triển khai. Cập nhật: 2026-07-23

## 1. Bài toán

Tạo một AI tự động chạy báo cáo phân tích **sales** & **Google Ads performance** cho website Shopify, so sánh giai đoạn **có chạy Google Ads** vs **không chạy**.

**Mục tiêu xác định:**
- **Doanh thu (revenue)**: biến động ra sao giữa các tuần/tháng.
- **Nhóm sản phẩm**: nhóm nào đang tăng/giảm sales.
- **Unit economics**: AOV và revenue per session thay đổi thế nào.
- **Ads**: spend, ROAS, CPA biến động ra sao.
- **Incrementality**: Google Ads có tạo ra tăng trưởng **thực** (incremental) hay chỉ kéo traffic mà không ra đơn.
- **Đề xuất cuối**: nên **scale**, **giữ**, hay **giảm** ngân sách Google Ads.

## 2. Phạm vi đã chốt

| Yếu tố | Quyết định |
|---|---|
| Mục đích | Dùng **nội bộ, cho 1 shop** (không multi-tenant) |
| Kiểu chạy | **Tự động theo lịch** (hàng tuần/tháng, gửi report) |
| Độ chặt incrementality | **So sánh ON vs OFF theo thời gian** (quasi-experiment, có kiểm soát mùa vụ cơ bản) |
| Stack | **Python** (pandas + LLM API) |

## 3. Nguyên tắc kiến trúc quan trọng nhất

> **Code tính số, LLM chỉ diễn giải.**
> Không để LLM tự tính ROAS/thống kê — nó sẽ sai và không reproducible.
> LLM chỉ đọc các con số đã tính chính xác rồi viết narrative + recommendation.

Bài toán chia làm **3 lớp** (không gộp làm một):
1. **Data pipeline (ETL)**: Kéo dữ liệu Shopify + Google Ads → chuẩn hóa → lưu.
2. **Analytics logic** (phần "thông minh" thật): tính revenue trend, AOV, revenue/session, ROAS, CPA, và **đo incrementality**.
3. **AI layer (LLM)**: đọc số đã tính → viết báo cáo → đề xuất scale/hold/cut.

## 4. Kiến trúc tổng thể

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────────┐
│  EXTRACT    │ --> │  STORE       │ --> │  ANALYZE    │ --> │  NARRATE     │
│ Shopify API │     │ SQLite/      │     │ pandas:     │     │ LLM đọc số   │
│ GoogleAds   │     │ Parquet      │     │ metrics +   │     │ → viết report│
│ API         │     │              │     │ incremental │     │ + đề xuất    │
└─────────────┘     └──────────────┘     └─────────────┘     └──────────────┘
      ▲                                                              │
      │                                                              ▼
  ┌────────┐                                                  ┌────────────┐
  │Scheduler│ (Windows Task Scheduler chạy hàng tuần)          │ Email/Slack│
  └────────┘                                                  └────────────┘
```

## 5. Cấu trúc thư mục đề xuất

```
sales_ads_reporter/
├── extract/
│   ├── shopify.py        # kéo orders, sessions, products
│   └── google_ads.py     # kéo spend, clicks, conversions, ROAS
├── store/
│   └── db.py             # SQLite: raw + daily aggregates
├── analyze/
│   ├── revenue.py        # revenue theo tuần/tháng, theo nhóm SP
│   ├── unit_economics.py # AOV, revenue/session
│   ├── ads.py            # spend, ROAS, CPA, biến động
│   └── incrementality.py # so sánh ON vs OFF ← phần lõi
├── report/
│   ├── narrate.py        # gọi LLM với số liệu đã tính
│   └── template.py       # cấu trúc prompt + format output
├── deliver/
│   └── send.py           # gửi email/Slack
├── config.yaml           # API keys, ngưỡng, lịch
└── main.py               # orchestrate toàn bộ
```

## 6. Ba phần đáng lưu ý nhất

### 6.1. Dữ liệu — kéo cái gì (mức tối thiểu)

- **Shopify (Admin API)**:
  - `orders`: revenue, `line_items` → nhóm SP, `created_at`.
  - `sessions` (từ Shopify Analytics): cần cho revenue/session và AOV.
- **Google Ads API** (theo ngày): `cost`, `clicks`, `impressions`, `conversions`, `conversion_value`.
  - ROAS = conversion_value / cost
  - CPA = cost / conversions
- **TỐI QUAN TRỌNG**: lưu **mốc ON/OFF** — ngày nào Ads bật, ngày nào tắt.
  Đây là biến then chốt cho incrementality. Ghi tay vào bảng `ad_periods` cũng được.

### 6.2. Incrementality ON/OFF — làm cho đúng

Đừng chỉ so "doanh thu tuần ON" vs "doanh thu tuần OFF" thô, vì nhiễu bởi mùa vụ/khuyến mãi.

Cách làm đúng ở mức này:
- Tách revenue thành **paid-attributed** vs **organic/direct** (theo nguồn traffic).
- Câu hỏi thật: *khi bật Ads, doanh thu organic có bị "ăn mòn" (cannibalization) không?*
  - VD: paid tăng 100 nhưng organic giảm 80 → incremental thật chỉ 20.
- Chỉ số cốt lõi: **iROAS (incremental ROAS)**
  = (revenue giai đoạn ON − revenue baseline OFF) / spend.
  So sánh nhiều chu kỳ ON/OFF để giảm nhiễu.
- **Nêu rõ giới hạn**: đây là quasi-experiment, không phải RCT.
  Báo cáo phải ghi mức độ tin cậy + confounders (khuyến mãi, mùa vụ, PR...).

**Các cấp độ đo incrementality (tham khảo, ta đang ở mức trung bình):**
- *Yếu*: before-after — dễ nhưng nhiễu bởi mùa vụ, khuyến mãi.
- *Trung bình (đang chọn)*: so sánh ON vs OFF, có kiểm soát baseline/mùa vụ.
- *Mạnh (chuẩn)*: Geo holdout / Ghost ads / conversion lift test — cần thiết kế thí nghiệm chủ động.

### 6.3. LLM layer

Truyền cho LLM một **JSON số liệu đã tính sẵn** + yêu cầu output có cấu trúc cố định:
- (a) tóm tắt revenue trend
- (b) nhóm SP tăng/giảm
- (c) đánh giá Ads + iROAS
- (d) khuyến nghị **scale/hold/cut** kèm lý do định lượng

Dùng Claude API (chọn model/SDK khi code tới bước này).

## 7. Lộ trình triển khai (thứ tự nên làm)

1. **Tuần 1 — Data**: viết extractor Shopify + Google Ads, lưu SQLite. Verify số khớp dashboard gốc.
2. **Tuần 1–2 — Metrics**: revenue trend, AOV, rev/session, ROAS, CPA. Số phải khớp.
3. **Tuần 2 — Incrementality**: bảng `ad_periods`, tách paid/organic, tính iROAS.
4. **Tuần 3 — LLM + report**: prompt, narrate, format.
5. **Tuần 3 — Deliver + schedule**: Windows Task Scheduler chạy `main.py` hàng tuần, gửi email.

## 8. Việc cần chuẩn bị / câu hỏi mở

- [ ] Đã có **Shopify Admin API token** chưa?
- [ ] Đã có **Google Ads API** (developer token + OAuth) chưa?
- [ ] Bước tiếp theo: dựng khung dự án (scaffold) HAY đi sâu vào một phần trước
      (gợi ý bắt đầu từ `incrementality.py` — lõi giá trị, hoặc từ extractor để có data thật).
```

