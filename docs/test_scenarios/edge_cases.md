# AVE Audit Hub — Edge Cases

Các tình huống ngoại lệ để kiểm tra độ bền hệ thống.  
File test nằm trong `test_files/04_edge_cases/`.

---

## EC01 — Backend offline (Mock Mode)

**Tình huống:** Frontend bật, backend tắt hoặc crash

**Cách test:** Tắt uvicorn → reload http://localhost:5173

**Expected:**
- TopBar hiển thị `Offline` + `(Mock Mode)`
- Vẫn tạo được session mock (ID dạng `MOCK-XXXXXX`)
- Vẫn xem được findings giả lập (3 findings mock cứng)
- Không trắng màn hình, không crash browser

---

## EC02 — Upload file quá dung lượng (413)

**Tình huống:** File lớn hơn `MAX_FILE_SIZE_MB` trong `.env` (mặc định 50 MB)

**Cách test:** Đặt `MAX_FILE_SIZE_MB=1` trong `.env` → restart backend → upload `Oversize_Attachment.txt` (~5 MB)

**Expected:**
- Backend trả về HTTP 413
- Frontend: thông báo lỗi đỏ `Upload failed. File size too large.`
- Các file hợp lệ khác vẫn upload được sau đó

---

## EC03 — Run khi chưa upload file

**Tình huống:** Tạo session → nhấn Run ngay không upload gì

**Cách test:**
```bash
SESSION=$(curl -s -X POST http://localhost:8000/api/v1/sessions | python -c "import sys,json; print(json.load(sys.stdin)['session_id'])")
curl -s -X POST "http://localhost:8000/api/v1/sessions/$SESSION/run" -d "stage=BOTH" -H "Content-Type: application/x-www-form-urlencoded"
```

**Expected:**
- HTTP 404: `"No files found for this session"`
- Frontend hiển thị lỗi dưới nút Run

---

## EC04 — Upload nhiều request riêng lẻ → validation fail khi run

**Tình huống:** Upload file INTERIM và FIELDWORK trong 2 request riêng → tạo 2 bundle riêng biệt, mỗi bundle thiếu file

**Cách test:**
```bash
# Request 1 — chỉ INTERIM
curl -X POST ".../upload" -F "files=@sop_procurement.docx" -F "files=@risk_matrix.xlsx"
# Request 2 — chỉ FIELDWORK (bundle_id khác)
curl -X POST ".../upload" -F "files=@trial_balance.xlsx" -F "files=@bank_statement.pdf"
# Run
curl -X POST ".../run" -d "stage=BOTH"
```

**Expected:**
- HTTP 400: `Validation failed`
- Lỗi liệt kê: `INTERIM_DOC_REQUIRED`, `FIELDWORK_XLSX_REQUIRED`

**Fix:** Upload tất cả file trong 1 request duy nhất

---

## EC05 — LLM timeout hoặc hết quota (Groq rate limit)

**Tình huống:** API Groq trả về 429 Too Many Requests hoặc timeout sau 120s

**Cách test:** Đặt `GROQ_API_KEY=invalid_key_xxx` trong `.env` → restart → chạy pipeline

**Expected:**
- Pipeline không crash — orchestrator bắt exception, dùng fallback
- HTTP 200 trả về, nhưng `findings_count = 1` (Mock finding)
- Description finding = "Mock finding"
- Changelog ghi nhận lỗi LLM

---

## EC06 — Định dạng file không hỗ trợ

**Tình huống:** Upload file `.exe`, `.zip`, `.rar`

**Cách test:** Tạo file `test.exe` bất kỳ → upload

**Expected:**
- File được nhận, format phân loại = `TXT` (fallback)
- Stage = `BOTH` (không nhận ra keyword)
- File lưu vào uploads/ nhưng extraction trả về rỗng
- Pipeline không crash

---

## EC07 — Thiếu Tesseract OCR

**Tình huống:** Upload ảnh scan (`.png`, `.jpg`) khi server chưa cài Tesseract

**Cách test:** Upload `inventory_count.png` → chạy pipeline

**Expected:**
- Pipeline không crash
- Extraction metadata ghi `ocr_unavailable` hoặc content rỗng
- Các file khác vẫn xử lý bình thường
- Finding từ file khác vẫn xuất hiện

---

## EC08 — File PDF bị hỏng (Corrupted)

**File test:** `test_files/04_edge_cases/Corrupted_PDF.pdf`

**Expected:**
- Upload: HTTP 200, status = `VALID` (hệ thống nhận file trước khi parse)
- Extraction: pdfplumber throw exception → bắt được → content rỗng
- Pipeline: tiếp tục với các file còn lại
- Findings vẫn xuất hiện từ file hợp lệ

---

## EC09 — CSV thiếu cột schema

**File test:** `test_files/04_edge_cases/Trial_Balance_Missing_Columns.csv`

**Nội dung:** Có cột Account Code, Account Name, Debit, Credit — thiếu cột Balance

**Expected:**
- Schema detect: nhận ra TRIAL_BALANCE nhưng column_mapping thiếu `balance`
- Normalize: thêm cột `balance = None`
- Pipeline: không crash, tiếp tục
- Findings từ file này có thể ít hơn bình thường

---

## EC10 — Journal entries có dữ liệu lỗi

**File test:** `test_files/04_edge_cases/Journal_With_Errors.csv`

**Nội dung:**
- `JV-9002`: debit = "not-a-number" (không phải số)
- `JV-9003`: date = rỗng (thiếu ngày)

**Expected:**
- `pd.to_numeric(errors='coerce')` chuyển "not-a-number" → NaN
- Dòng thiếu ngày: anomaly detector bỏ qua hoặc flag là bất thường
- Pipeline không crash
- JV-9001 và JV-9004 hợp lệ vẫn được xử lý

---

## EC11 — Session ID không tồn tại

**Cách test:**
```bash
curl http://localhost:8000/api/v1/sessions/xxxxxxxx
```

**Expected:**
- HTTP 404: `Session not found`

---

## EC12 — Chạy lại pipeline cùng session (idempotency)

**Tình huống:** Run pipeline lần 2 với cùng session và cùng file

**Expected:**
- Pipeline hoàn thành bình thường
- `findings_count` không tăng gấp đôi
- DB không tạo duplicate AuditFinding (idempotency_key đã tồn tại → skip)
- Versioned notes ghi thêm lần chạy mới

---

## EC13 — Download khi chưa chạy pipeline

**Cách test:**
```bash
# Tạo session, upload file, KHÔNG run
curl http://localhost:8000/api/v1/sessions/{id}/download/issue_log
```

**Expected:**
- HTTP 404: `Output file not found. Run the pipeline first.`

---

## EC14 — Download loại file không hợp lệ

**Cách test:**
```bash
curl http://localhost:8000/api/v1/sessions/{id}/download/invalid_type
```

**Expected:**
- HTTP 400: `Unknown output type`
