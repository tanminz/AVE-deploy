# AVE Audit Hub — Test Cases

Kiểm thử black-box từ góc độ người dùng qua giao diện web.  
Pre-condition chung: Backend chạy tại `localhost:8000`, Frontend tại `localhost:5173`.

---

## TC01 — Khởi tạo Session thành công

**Steps:**
1. Mở http://localhost:5173
2. Kiểm tra TopBar: biểu tượng trạng thái phải là `Operational` (màu xanh)
3. Nhấn **"Create New Session"**

**Expected:**
- Nút disable 1–2 giây
- Session ID 8 ký tự xuất hiện ở Session Metadata và TopBar
- Tự động chuyển sang tab Upload

---

## TC02 — Load lại Session cũ

**Pre-condition:** Có Session ID từ lần chạy trước

**Steps:**
1. Nhập Session ID vào ô "Load Existing Session"
2. Nhấn Load

**Expected:**
- Hệ thống load thông tin session: files_count, bundles_count
- Chuyển sang tab Upload
- Không tạo session mới

---

## TC03 — Upload bundle hợp lệ (full pipeline)

**Pre-condition:** Có Session ID (TC01)

**Steps:**
1. Vào tab Upload
2. Kéo thả toàn bộ 13 file từ `test_files/01_full_pipeline/`
3. Nhấn **"Upload Bundle"**

**Expected:**
- Tất cả 13 file hiển thị status `VALID`
- Format nhận đúng: DOCX, PDF, XLSX, CSV, IMAGE
- Validation errors = 0
- files_count trên TopBar cập nhật = 13

---

## TC04 — Upload thiếu file bắt buộc

**Steps:**
1. Tạo Session mới
2. Chỉ upload 2 file: `trial_balance.xlsx` và `bank_statement.pdf`
3. Chọn Stage BOTH → Run Audit

**Expected:**
- Run trả về HTTP 400
- Thông báo lỗi: `Validation failed — INTERIM_DOC_REQUIRED`
- Liệt kê các rule vi phạm

---

## TC05 — Chạy Audit stage BOTH

**Pre-condition:** TC03 đã xong

**Steps:**
1. Vào tab Run
2. Chọn Stage: **BOTH**
3. Nhấn **"Run Audit"**
4. Chờ 30–120 giây

**Expected:**
- Nút chuyển `Running...` và disabled trong khi chạy
- Sau khi xong: tự động chuyển sang tab Results
- findings_count ≥ 1
- anomalies_count ≥ 3
- Tất cả 11 tasks trạng thái COMPLETED

---

## TC06 — Chạy Audit stage INTERIM-only

**Pre-condition:** Upload 4 file từ `test_files/02_interim_only/`

**Steps:**
1. Chọn Stage: **INTERIM** → Run Audit

**Expected:**
- HTTP 200, pipeline hoàn thành
- Không báo validation error về FIELDWORK
- Findings về kiểm soát nội bộ xuất hiện
- Không có finding reconciliation/ageing

---

## TC07 — Chạy Audit stage FIELDWORK-only

**Pre-condition:** Upload 7 file từ `test_files/03_fieldwork_only/`

**Steps:**
1. Chọn Stage: **FIELDWORK** → Run Audit

**Expected:**
- HTTP 200, pipeline hoàn thành
- Finding CRITICAL: Reconciliation difference 5,560,000
- Anomaly flags từ journal entries và trial balance

---

## TC08 — Xem và lọc Findings

**Pre-condition:** TC05 đã xong

**Steps:**
1. Vào tab Results
2. Kiểm tra 3 KPI card: Findings, Anomalies, Consolidated — phải > 0
3. Lọc Severity = **CRITICAL**
4. Search keyword "reconciliation"

**Expected:**
- KPI cards hiển thị đúng số liệu từ pipeline
- Lọc Severity thu gọn bảng chỉ còn CRITICAL findings
- Search tìm đúng finding có chứa keyword

---

## TC09 — Gửi Feedback ACCEPT

**Pre-condition:** Có findings trong bảng

**Steps:**
1. Nhấn **"Feedback"** trên finding đầu tiên
2. Modal hiện lên — kiểm tra description đúng với finding
3. Chọn Action: **ACCEPT**
4. Nhập Comment: "Đã xác nhận với khách hàng, số liệu chênh lệch do exchange rate."
5. Nhấn Submit

**Expected:**
- Modal đóng
- API trả về `{"status": "feedback_recorded", "action": "ACCEPT"}`
- Finding status cập nhật thành `IN_PROGRESS`

---

## TC10 — Gửi Feedback MODIFY với corrected_value

**Steps:**
1. Nhấn Feedback trên finding có Severity CRITICAL
2. Chọn Action: **MODIFY**
3. Nhập Comment và Corrected Value: `{"severity": "HIGH", "note": "Auditor adjusted"}`
4. Submit

**Expected:**
- `feedback_recorded`, action = MODIFY
- feedback_id trả về trong response

---

## TC11 — Gửi Feedback REJECT

**Steps:**
1. Feedback trên một finding
2. Action: **REJECT**
3. Comment: "False positive — đã xác nhận số khớp."

**Expected:**
- `feedback_recorded`, action = REJECT

---

## TC12 — Download tất cả output

**Pre-condition:** Pipeline đã chạy xong

**Steps:** Nhấn Download lần lượt cho:
1. Issue Log (XLSX)
2. Audit Memo (DOCX)
3. Risk Register (XLSX)
4. Evidence PDF
5. Versioned Notes (MD)

**Expected:**

| File | Kích thước tối thiểu | Kiểm tra nhanh |
|------|---------------------|---------------|
| `issue_log_*.xlsx` | > 5 KB | Mở → có bảng findings |
| `audit_memo_*.docx` | > 10 KB | Mở → có văn bản tường thuật |
| `risk_register_*.xlsx` | > 4 KB | Mở → có cột risk_score |
| `evidence_*.pdf` | > 1 KB | Mở được, không lỗi |
| `versioned_notes_*.md` | > 100 B | Có dòng changelog |

---

## TC13 — Download khi chưa chạy pipeline

**Steps:**
1. Tạo Session mới, upload file, nhưng **không Run**
2. Thử nhấn Download Issue Log

**Expected:**
- HTTP 404: `Output file not found. Run the pipeline first.`
- Frontend hiển thị thông báo lỗi

---

## TC14 — Chạy lại pipeline cùng session (idempotency)

**Pre-condition:** TC05 đã xong, đã có findings trong DB

**Steps:**
1. Dùng cùng Session ID
2. Run Audit lần 2 với cùng stage

**Expected:**
- Pipeline chạy thành công
- findings_count không tăng gấp đôi (idempotency_key ngăn duplicate)
- Changelog ghi thêm lần chạy thứ 2

---

## TC15 — Kiểm tra Execution Plan

**Pre-condition:** TC05 đã xong

**Steps:**
```bash
curl http://localhost:8000/api/v1/sessions/{session_id}/execution-plan
```

**Expected:**
```json
{
  "audit_scope": { "stage": "BOTH", "risk_profile": "MEDIUM" },
  "execution_plan": { "tasks": [...11 tasks...] }
}
```
- Tất cả tasks có `status` và `assigned_agent`
- Thứ tự priority: 1 → 7

---

## TC16 — Kiểm tra Consolidated Findings

**Pre-condition:** TC05 đã xong (stage=BOTH)

**Steps:**
```bash
curl http://localhost:8000/api/v1/sessions/{session_id}/consolidated-findings
```

**Expected:**
- Array ≥ 1 item
- Mỗi item có: `materiality`, `review_flag`, `confidence_score`
- Finding reconciliation → `materiality: HIGHLY_MATERIAL`

---

## TC17 — Evidence Links

**Steps:**
```bash
# Lấy finding ID trước
curl http://localhost:8000/api/v1/sessions/{session_id}/findings
# Sau đó
curl http://localhost:8000/api/v1/findings/{finding_id}/evidence-links
```

**Expected:**
- Finding reconciliation có evidence link trỏ về `reconciliation.xlsx`
- Reference: `"Reconciliation!Row 1"`
