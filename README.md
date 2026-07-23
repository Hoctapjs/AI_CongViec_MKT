# AI_CongViec_MKT — AI Báo cáo Sales & Google Ads cho Shopify

Một ứng dụng **Streamlit** tự động phân tích doanh thu và hiệu quả **Google Ads** cho một website
Shopify, so sánh giai đoạn **có chạy Ads (ON)** vs **không chạy (OFF)**, và dùng **Claude (Anthropic)**
để viết báo cáo + đề xuất **scale / hold / cut** ngân sách quảng cáo.

> **Trạng thái**: chạy được end-to-end bằng **mock data** (dữ liệu giả). Chưa cắm API Shopify/Google Ads thật.

---

## 1. Ứng dụng này trả lời câu hỏi gì?

- **Doanh thu** biến động ra sao giữa các tuần/tháng? AOV và revenue/session thay đổi thế nào?
- **Nhóm sản phẩm** nào đang tăng/giảm sales?
- **Google Ads**: spend, ROAS, CPA đang biến động ra sao?
- **Câu hỏi lõi — Incrementality**: Google Ads tạo ra tăng trưởng **THỰC** hay chỉ kéo traffic /
  ăn mòn doanh thu organic? (đo bằng **iROAS** và **cannibalization**)
- **Kết luận**: nên **scale / hold / cut** ngân sách Google Ads?

---

## 2. Nguyên tắc thiết kế quan trọng nhất

> **Code tính số — LLM chỉ diễn giải.**

Mọi con số (ROAS, iROAS, AOV...) được **code Python tính chính xác** rồi mới đưa cho Claude.
Claude **không tự tính toán thống kê** (sẽ sai, không reproducible) — nó chỉ đọc số đã tính,
viết narrative và đưa khuyến nghị. Đây là điều cần hiểu trước khi sửa bất kỳ phần nào.

---

## 3. Kiến trúc & luồng dữ liệu

```
EXTRACT ───────► STORE ────────► ANALYZE ──────────► NARRATE ──────► UI
Shopify/GAds     SQLite          pandas:             Claude đọc số    Streamlit
(hoặc mock)      reporter.db     metrics +           → viết report    Dashboard/
                                 incrementality      + scale/hold/cut  Report
```

Luồng khi bấm **Run analysis** trong app:
1. `extract/` kéo dữ liệu (mock hoặc real) → `store/db.py` ghi vào SQLite.
2. `analyze/pipeline.py` tính toàn bộ metric → gói vào `MetricsBundle` (typed, pydantic).
3. Trang **Dashboard** vẽ chart từ `MetricsBundle`.
4. Trang **Report** gửi `MetricsBundle` (JSON) cho Claude → nhận `ReportOutput` (JSON có cấu trúc).

---

## 4. Cấu trúc thư mục

```
sales_ads_reporter/
├── app.py                     # Điểm vào Streamlit (trang chủ)
├── pages/
│   ├── 1_Config.py            # Nhập token, cấu hình, mốc ON/OFF, nút Run
│   ├── 2_Dashboard.py         # KPI cards + charts
│   ├── 3_Report.py            # Báo cáo Claude + đề xuất scale/hold/cut
│   └── 4_History.py           # Lịch sử các lần chạy
├── core/
│   ├── config.py              # Settings (giữ trong session_state) + danh sách model LLM
│   └── models.py              # Typed models: MetricsBundle, IncrementalityResult, ReportOutput...
├── extract/
│   ├── base.py                # Interface chung (đổi mock ↔ real chỉ bằng 1 flag)
│   ├── mock.py                # Sinh dữ liệu giả ~90 ngày, có xen kẽ ON/OFF + nhiễu mùa vụ
│   ├── pipeline.py            # Orchestrate extract → DB (real extractor: TODO ở M8)
│   ├── shopify.py             # (TODO) Shopify Admin API thật
│   └── google_ads.py          # (TODO) Google Ads API thật
├── analyze/
│   ├── revenue.py             # Revenue trend, AOV, revenue/session
│   ├── unit_economics.py      # Product trends theo nhóm SP
│   ├── ads.py                 # Spend, ROAS, CPA
│   ├── incrementality.py      # ★ iROAS + cannibalization (phần giá trị nhất)
│   └── pipeline.py            # Gộp tất cả → MetricsBundle
├── report/
│   ├── prompt.py              # System prompt + JSON schema cho output
│   ├── narrate.py             # Gọi Claude API (structured outputs)
│   └── charts.py              # Chart builders (Plotly)
├── store/
│   └── db.py                  # SQLite: raw tables + run history
└── requirements.txt
```

---

## 5. Các chỉ số & công thức (code tính)

| Chỉ số | Công thức | File |
|---|---|---|
| AOV | revenue / số đơn | `analyze/revenue.py` |
| Revenue/session | revenue / sessions | `analyze/revenue.py` |
| ROAS | conversion_value / cost | `analyze/ads.py` |
| CPA | cost / conversions | `analyze/ads.py` |
| **iROAS** | (revenue kỳ ON − baseline OFF) / spend | `analyze/incrementality.py` |
| **Cannibalization** | % doanh thu organic giảm khi bật Ads | `analyze/incrementality.py` |

**Cách đọc kết luận:**
- iROAS cao + cannibalization thấp → Ads tạo đơn thật → **scale**.
- iROAS thấp hoặc cannibalization cao → Ads chỉ kéo traffic / ăn organic → **cut**.
- Ở giữa → **hold**.
- ⚠️ Đây là **quasi-experiment** (so sánh ON/OFF theo thời gian), **không phải RCT** —
  chưa kiểm soát hết confounders (khuyến mãi, mùa vụ). Báo cáo luôn nêu mức độ tin cậy.

---

## 6. Chạy trên máy (local)

Yêu cầu: **Python 3.11+**.

```bash
# 1. Vào thư mục app
cd sales_ads_reporter

# 2. (khuyến nghị) tạo virtualenv
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 3. Cài dependencies
pip install -r requirements.txt

# 4. Chạy
streamlit run app.py
```

App mở ở `http://localhost:8501`.

**Các bước trong app:**
1. Trang **⚙️ Config**: giữ bật toggle **🧪 Mock data** (để chạy với dữ liệu giả).
2. Tab **🤖 Claude**: dán **Anthropic API key** (`sk-ant-...`), chọn model
   (mặc định **Haiku 4.5** — nhanh & rẻ; hoặc **Opus 4.8** — mạnh hơn).
3. Bấm **▶️ Run analysis** → sang **📈 Dashboard** xem chart.
4. Sang **📝 Report** → bấm **🤖 Sinh báo cáo** để Claude viết báo cáo + đề xuất.

> API key được nhập **mỗi phiên**, giữ trong bộ nhớ session, **không ghi ra đĩa**.

---

## 7. Deploy lên Streamlit Community Cloud (miễn phí)

1. Vào https://share.streamlit.io → đăng nhập GitHub.
2. **Create app** → **Deploy a public app from GitHub**.
3. Điền:
   - Repository: `Hoctapjs/AI_CongViec_MKT`
   - Branch: `main`
   - **Main file path**: `sales_ads_reporter/app.py`  ⚠️ (không phải `app.py`)
4. (Advanced settings) chọn **Python 3.11**.
5. **Deploy**.

App deploy công khai — người dùng **tự nhập API key của họ**, nên bạn không tốn tiền API.
Mỗi lần `git push` lên `main`, Streamlit Cloud tự deploy lại.

> **Lưu ý**: filesystem trên Streamlit Cloud là ephemeral — SQLite & history mất khi app ngủ
> hoặc redeploy. Với bản demo mock thì không sao (mỗi lần Run sinh lại data).

---

## 8. Dành cho AI agent / lập trình viên muốn mở rộng

Nếu bạn dùng một AI coding agent (Claude Code, Cursor...) để làm việc trên repo này,
đây là những điều cần nắm:

- **Nguyên tắc bất di bất dịch**: thêm/sửa chỉ số → sửa trong `analyze/`, **không** để LLM tự tính.
  LLM chỉ nhận `MetricsBundle` đã tính sẵn (xem `report/prompt.py`).
- **Đổi mock ↔ real data**: chỉ qua flag `settings.use_mock`. Real extractor implement cùng
  interface trong `extract/base.py` (`SalesExtractor`, `AdsExtractor`). Hiện `extract/pipeline.py`
  `raise NotImplementedError` cho real — đó là việc **M8**.
- **Typed everywhere**: mọi dữ liệu qua các pydantic model trong `core/models.py`.
- **Model LLM**: khai báo trong `core/config.py` → `LLM_MODELS`. Haiku 4.5 **không** hỗ trợ
  adaptive thinking → `report/narrate.py` tự bỏ tham số `thinking` khi model là Haiku.
- **Lộ trình còn lại**:
  - **M8** — cắm Shopify Admin API + Google Ads API thật.
  - **M9** — scheduler chạy báo cáo tự động theo lịch (cần cơ chế lưu token bền hơn,
    vì hiện token chỉ nhập theo phiên).

Tài liệu kế hoạch chi tiết: [`AI_Sales_Ads_Reporter_KeHoach.md`](AI_Sales_Ads_Reporter_KeHoach.md)
(bài toán) và [`AI_Sales_Ads_Reporter_BuildPlan.md`](AI_Sales_Ads_Reporter_BuildPlan.md) (plan build M1–M9).

---

## 9. Tech stack

- **Python 3.11**, **Streamlit** (UI), **pandas** (phân tích), **Plotly** (chart)
- **pydantic** (typed models), **SQLite** (lưu trữ)
- **Claude / Anthropic API** (`anthropic` SDK) — model Haiku 4.5 hoặc Opus 4.8
