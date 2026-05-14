# AVE Audit Hub — Hướng dẫn chạy, test và kết quả dự kiến

---

## Mục lục

1. [Yêu cầu](#1-yêu-cầu)
2. [Cài đặt lần đầu](#2-cài-đặt-lần-đầu)
3. [Cấu hình .env](#3-cấu-hình-env)
4. [Chạy backend và frontend](#4-chạy-backend-và-frontend)
5. [Test tự động (pytest + npm)](#5-test-tự-động-pytest--npm)
6. [Test qua giao diện web (UI)](#6-test-qua-giao-diện-web-ui)
7. [Test qua API (curl)](#7-test-qua-api-curl)
8. [Kết quả dự kiến](#8-kết-quả-dự-kiến)
9. [Test cases chuẩn (TC01–TC06)](#9-test-cases-chuẩn-tc01tc06)
10. [Edge cases (EC01–EC07)](#10-edge-cases-ec01ec07)
11. [Lỗi thường gặp](#11-lỗi-thường-gặp)
12. [Ghi chú vận hành](#12-ghi-chú-vận-hành)

---

## 1. Yêu cầu

| Công cụ | Phiên bản tối thiểu | Ghi chú |
|---------|-------------------|---------|
| Python  | 3.11+             | Bắt buộc |
| Node.js | 18+               | Bắt buộc |
| npm     | 9+                | Bắt buộc |
| Tesseract OCR | bất kỳ | Tùy chọn — cần để đọc file ảnh/scan |
| pypff   | bất kỳ            | Tùy chọn — cần để xử lý file `.pst` |

---

## 2. Cài đặt lần đầu

### 2.1 Tạo virtual environment (khuyến nghị)

```bash
cd "AVE_1.0-main (1)\AVE_1.0-main"
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS
```

### 2.2 Cài Python dependencies

```bash
pip install -r requirements.txt
```

### 2.3 Cài frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 2.4 Tạo thư mục runtime

```bash
mkdir uploads
mkdir outputs
```

---

## 3. Cấu hình .env

Tạo file `.env` ở thư mục gốc (cạnh `main.py`):

```env
# LLM Provider — chọn 1 trong 3: groq | mistral | ollama
LLM_PROVIDER=groq

# Groq (miễn phí tại https://console.groq.com → API Keys)
GROQ_API_KEY=<your_groq_api_key>

# Mistral (nếu dùng mistral thay groq)
MISTRAL_API_KEY=

# Ollama (nếu chạy LLM local)
OLLAMA_URL=http://localhost:11434

# Database — để mặc định, SQLite tạo tự động
DATABASE_URL=sqlite:///./audit_mvp.db

# Giới hạn upload và thư mục lưu file
MAX_FILE_SIZE_MB=50
UPLOAD_DIR=uploads
OUTPUT_DIR=outputs
```

**Lưu ý về LLM provider:**

| Provider | Key cần thiết | Model dùng | Ghi chú |
|----------|-------------|-----------|---------|
| `groq`   | `GROQ_API_KEY` | llama-3.3-70b (reasoning), llama-3.1-8b (extraction) | Miễn phí, nhanh |
| `mistral`| `MISTRAL_API_KEY` | mistral-large (reasoning), mistral-small (extraction) | Trả phí |
| `ollama` | Không cần | mistral (reasoning), llama3.1:8b (extraction) | Cần Ollama local |

Nếu không có API key: hệ thống vẫn chạy ở **Mock Mode** — trả về "Mock finding" thay vì gọi LLM thật.

---

## 4. Chạy backend và frontend

Mở **2 terminal riêng biệt**:

### Terminal 1 — Backend

```bash
cd "AVE_1.0-main (1)\AVE_1.0-main"
uvicorn main:app --reload --port 8000
```

Kết quả dự kiến:
```
INFO:     Started server process [xxxxx]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

Xác nhận backend hoạt động:
```bash
curl http://localhost:8000/api/v1/ping
# Expected: {"status":"ok"}

curl http://localhost:8000/health
# Expected: {"status":"ok","llm_provider":"groq"}
```

### Terminal 2 — Frontend

```bash
cd "AVE_1.0-main (1)\AVE_1.0-main\frontend"
npm run dev
```

Kết quả dự kiến:
```
  VITE v5.x  ready in xxx ms
  ➜  Local:   http://localhost:5173/
```

Mở trình duyệt tại: **http://localhost:5173**

---

## 5. Test tự động (pytest + npm)

### 5.1 Backend — pytest integration test

`test_pipeline.py` chạy full pipeline qua HTTP, cần backend đang chạy:

```bash
# Đảm bảo backend đang chạy trước
pytest test_pipeline.py -v --tb=short
```

File test dùng data từ thư mục `test_data/`. Các file đã có sẵn:

```
test_data/
  journal_entries.csv
  trial_balance.xlsx
  sop_procurement.docx
  walkthrough_notes.pdf
  risk_matrix.csv
  lead_schedule.csv
  ageing.csv
  reconciliation.csv
  bank_confirmation.pdf
```

Kết quả dự kiến:
```
test_pipeline.py::test_full_flow PASSED

Session: xxxxxxxx
Upload: {..., "files": [9 files], ...}
Findings: 1
Anomalies: 3
Outputs: {"issue_log": "...", "memo": "...", "risk_register": "..."}
Issue log downloaded
Risk register downloaded
Memo downloaded
```

> **Lưu ý:** pytest chạy stage `INTERIM` — không yêu cầu file FIELDWORK bắt buộc.

### 5.2 Frontend — lint và build check

```bash
cd frontend
npm run lint
npm run build
```

Kết quả dự kiến:
- `npm run lint`: không có error (warnings về unused vars có thể bỏ qua)
- `npm run build`: kết thúc với `✓ built in x.xxs`, sinh ra thư mục `dist/`

---

## 6. Test qua giao diện web (UI)

### Bước 1 — Session (tab "Session")

1. Mở http://localhost:5173
2. Kiểm tra **TopBar** góc trên phải: biểu tượng `Operational` màu xanh (backend kết nối được)
3. Nhấn **"Create New Session"**
4. Kết quả: Session ID 8 ký tự xuất hiện (ví dụ `abc8884a`), tự động chuyển sang tab Upload

### Bước 2 — Upload (tab "Upload")

1. Kéo thả hoặc click để chọn file từ thư mục `sample_audit_documents/`
2. **Upload tất cả file trong 1 lần** (xem danh sách bên dưới)
3. Nhấn **"Upload Bundle"**
4. Kết quả dự kiến:
   - Mỗi file hiển thị status `VALID`
   - Validation errors = 0

**File khuyến nghị upload (full test):**

| File | Thư mục | Loại |
|------|---------|------|
| `sop_procurement.docx` | INTERIM | SOP/Policy |
| `policy_internal.docx` | INTERIM | Policy |
| `walkthrough_notes.pdf` | INTERIM | Walkthrough |
| `risk_matrix.xlsx` | INTERIM | Risk Matrix |
| `test_of_controls.xlsx` | INTERIM | Controls |
| `Journal_Entries_Interim.csv` | INTERIM | ERP data |
| `trial_balance.xlsx` | FIELDWORK | Trial Balance |
| `lead_schedule.xlsx` | FIELDWORK | Lead Schedule |
| `reconciliation.xlsx` | FIELDWORK | Reconciliation |
| `bank_statement.pdf` | FIELDWORK | Evidence PDF |
| `inventory_count.png` | FIELDWORK | Evidence Image |
| `Ageing.csv` | FIELDWORK | Ageing |
| `Journal_Entries_Fieldwork.csv` | FIELDWORK | ERP data |

### Bước 3 — Run (tab "Run")

1. Chọn stage: `BOTH` (hoặc `INTERIM` / `FIELDWORK`)
2. Nhấn **"Run Audit"**
3. Chờ 30–120 giây (phụ thuộc tốc độ LLM)
4. Kết quả: tự động chuyển sang tab Results

### Bước 4 — Results (tab "Results")

1. Kiểm tra 3 KPI card: **Findings**, **Anomalies**, **Consolidated** — phải > 0
2. Xem bảng Findings: mỗi dòng có Severity, Confidence Score, Evidence Links
3. Test filter: chọn Severity = `HIGH` hoặc `CRITICAL`
4. Test search: nhập keyword từ description
5. Nhấn **"Feedback"** trên 1 finding → chọn `ACCEPT` / `REJECT` / `MODIFY` → Submit
6. Nhấn **"Download"** cho từng loại output

---

## 7. Test qua API (curl)

### Full pipeline — copy nguyên block, chạy trong bash/git bash:

```bash
BASE="sample_audit_documents"  # thay bằng đường dẫn tuyệt đối nếu cần

# 1. Tạo session
SESSION=$(curl -s -X POST http://localhost:8000/api/v1/sessions \
  | python -c "import sys,json; print(json.load(sys.stdin)['session_id'])")
echo "Session: $SESSION"

# 2. Upload tất cả file trong 1 request duy nhất
curl -s -X POST "http://localhost:8000/api/v1/sessions/$SESSION/upload" \
  -F "files=@${BASE}/INTERIM/sop_procurement.docx" \
  -F "files=@${BASE}/INTERIM/policy_internal.docx" \
  -F "files=@${BASE}/INTERIM/walkthrough_notes.pdf" \
  -F "files=@${BASE}/INTERIM/risk_matrix.xlsx" \
  -F "files=@${BASE}/INTERIM/test_of_controls.xlsx" \
  -F "files=@${BASE}/INTERIM/Journal_Entries_Interim.csv" \
  -F "files=@${BASE}/FIELDWORK/trial_balance.xlsx" \
  -F "files=@${BASE}/FIELDWORK/lead_schedule.xlsx" \
  -F "files=@${BASE}/FIELDWORK/reconciliation.xlsx" \
  -F "files=@${BASE}/FIELDWORK/bank_statement.pdf" \
  -F "files=@${BASE}/FIELDWORK/inventory_count.png" \
  -F "files=@${BASE}/FIELDWORK/Ageing.csv" \
  -F "files=@${BASE}/FIELDWORK/Journal_Entries_Fieldwork.csv" \
  | python -c "
import sys, json
d = json.load(sys.stdin)
errs = (d.get('validation') or {}).get('errors', [])
print(f'Uploaded {len(d[\"files\"])} files | validation errors: {len(errs)}')
for e in errs: print(f'  [ERR] {e[\"rule_id\"]}: {e[\"message\"]}')
"

# 3. Chạy pipeline
curl -s -X POST "http://localhost:8000/api/v1/sessions/$SESSION/run" \
  -d "stage=BOTH" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  | python -c "
import sys, json
d = json.load(sys.stdin)
if 'detail' in d:
    print('ERROR:', d['detail'])
    exit(1)
print(f'findings:     {d.get(\"findings_count\")}')
print(f'anomalies:    {d.get(\"anomalies_count\")}')
print(f'consolidated: {d.get(\"consolidated_count\")}')
print('Tasks:')
for t in d.get('audit_tasks', []):
    print(f'  [{t[\"status\"]:9}] {t[\"task_type\"]}')
"

# 4. Xem findings chi tiết
curl -s "http://localhost:8000/api/v1/sessions/$SESSION/findings" \
  | python -c "
import sys, json
findings = json.load(sys.stdin)
print(f'Total findings: {len(findings)}')
for f in findings:
    print(f'  [{f[\"severity\"]}] {f[\"description\"][:80]}')
    print(f'       confidence:{f[\"confidence_score\"]} | materiality:{f[\"materiality\"]} | review:{f[\"review_flag\"]}')
"

# 5. Download issue log
curl -s "http://localhost:8000/api/v1/sessions/$SESSION/download/issue_log" \
  -o "test_output_issue_log.xlsx"
echo "Downloaded: test_output_issue_log.xlsx"

# 6. Gửi feedback
FINDING_ID=$(curl -s "http://localhost:8000/api/v1/sessions/$SESSION/findings" \
  | python -c "import sys,json; fs=json.load(sys.stdin); print(fs[0]['id'] if fs else '')")
if [ -n "$FINDING_ID" ]; then
  curl -s -X POST "http://localhost:8000/api/v1/findings/$FINDING_ID/feedback" \
    -d "action=ACCEPT&comment=Confirmed by auditor" \
    -H "Content-Type: application/x-www-form-urlencoded"
  echo ""
  echo "Feedback submitted for finding: $FINDING_ID"
fi
```

### API endpoints đầy đủ:

```bash
# Session
POST   /api/v1/sessions
GET    /api/v1/sessions/{id}
GET    /api/v1/sessions/{id}/files

# Upload & Run
POST   /api/v1/sessions/{id}/upload          # form: files[], bundle_id?
POST   /api/v1/sessions/{id}/run             # form: stage (INTERIM|FIELDWORK|BOTH)

# Kết quả
GET    /api/v1/sessions/{id}/findings
GET    /api/v1/sessions/{id}/consolidated-findings
GET    /api/v1/sessions/{id}/execution-plan

# Evidence
GET    /api/v1/findings/{id}/evidence-links

# Download (types: issue_log | memo | risk_register | evidence_pdf | versioned_notes)
GET    /api/v1/sessions/{id}/download/{type}

# Feedback
POST   /api/v1/findings/{id}/feedback        # form: action, comment, corrected_value?

# System
GET    /api/v1/accuracy-metrics
GET    /api/v1/knowledge-base
GET    /api/v1/ping
GET    /health
```

---

## 8. Kết quả dự kiến

### Sau khi upload 13 file sample:

| Metric | Giá trị dự kiến |
|--------|----------------|
| Files uploaded | 13 |
| Validation errors | 0 |
| Formats nhận ra | DOCX, PDF, XLSX, CSV, IMAGE |
| Stage tự phân loại | INTERIM / FIELDWORK / BOTH (theo tên file) |

### Sau khi chạy pipeline (stage=BOTH):

| Metric | Giá trị điển hình |
|--------|-----------------|
| `findings_count` | 1–5 |
| `anomalies_count` | 3–8 |
| `consolidated_count` | 1–3 |
| `audit_tasks` | 11–12, tất cả `COMPLETED` |
| Output files sinh ra | 5 file |

### Task flow — tất cả phải `COMPLETED`:

```
[COMPLETED] EXTRACT_DOCUMENTS   → DOC_AGENT    trích xuất 13 docs
[COMPLETED] NORMALIZE_TABLES    → DATA_AGENT   chuẩn hóa ~10 bảng
[COMPLETED] ANOMALY_DETECTION   → DATA_AGENT   phát hiện 3–8 flags
[COMPLETED] TEST_OF_CONTROLS    → AUDIT_AGENT  kiểm tra 9+ controls
[COMPLETED] RISK_MATRIX         → AUDIT_AGENT
[COMPLETED] RECONCILIATION      → AUDIT_AGENT
[COMPLETED] AGEING_ANALYSIS     → AUDIT_AGENT
[COMPLETED] EVIDENCE_VALIDATION → DOC_AGENT
[COMPLETED] AUDIT_REASONING     → AUDIT_AGENT  LLM tổng hợp findings
[COMPLETED] CONSOLIDATION       → AUDIT_AGENT
[COMPLETED] GENERATE_OUTPUTS    → AUDIT_AGENT  5 file output
[PENDING]   DEEP_DIVE_INVESTIGATION → AUDIT_AGENT  (tự thêm nếu có rủi ro cao)
```

### Findings điển hình:

| Finding | Severity | Confidence | Materiality |
|---------|----------|-----------|------------|
| Reconciliation difference: 5,560,000 | CRITICAL | 0.70 | HIGHLY_MATERIAL |
| LLM findings (tùy data) | LOW–HIGH | 0.5–0.9 | MATERIAL–HIGHLY_MATERIAL |

### Output files (thư mục `outputs/`):

| File | Nội dung |
|------|---------|
| `issue_log_{session}.xlsx` | Danh sách findings với severity, status, assignee |
| `audit_memo_{session}.docx` | Tường thuật tổng hợp phát hiện kiểm toán |
| `risk_register_{session}.xlsx` | Risk register với probability, impact, risk score |
| `evidence_{session}.pdf` | Evidence PDF đính kèm từng finding |
| `versioned_notes_{session}.md` | Changelog toàn bộ pipeline từ đầu đến cuối |

---

## 9. Test cases chuẩn (TC01–TC06)

### TC01: Khởi tạo Session thành công

**Pre-condition:** Backend tại `localhost:8000`, Frontend tại `localhost:5173`

**Steps:**
1. Mở http://localhost:5173
2. Nhấn **"Create Session"**

**Expected:**
- Nút disable 1–2 giây trong khi gọi API
- Session ID 8 ký tự xuất hiện ở Session Metadata và TopBar
- TopBar hiển thị trạng thái `Operational`

---

### TC02: Upload hồ sơ kiểm toán

**Pre-condition:** Có Session ID (TC01 đã xong)

**Steps:**
1. Kéo thả file từ `sample_audit_documents/INTERIM` và `sample_audit_documents/FIELDWORK`
2. Nhấn **"Upload Bundle"**

**Expected:**
- Giao diện hiển thị `Uploading...`
- Bảng Upload Queue liệt kê đầy đủ file với format đúng (DOCX, XLSX, CSV, PDF, IMAGE)
- Status mỗi file = `VALID`
- Validation errors = 0 (nếu upload đủ loại file bắt buộc)

---

### TC03: Thực thi Fieldwork Audit

**Pre-condition:** TC02 đã xong, có file FIELDWORK hợp lệ

**Steps:**
1. Chọn stage `FIELDWORK`
2. Nhấn **"Run Audit"**

**Expected:**
- Nút chuyển `Running...` và disabled
- Sau 30–120 giây: status `Completed`
- Tab Results hiện tự động

---

### TC04: Xem và lọc Findings

**Pre-condition:** TC03 đã xong, status = Completed

**Steps:**
1. Vào tab Results
2. Kiểm tra 3 KPI card: Findings, Anomalies, Consolidated > 0
3. Lọc Severity = `HIGH` hoặc `CRITICAL`
4. Search theo keyword từ description

**Expected:**
- Bảng lọc đúng theo severity
- Search thu gọn kết quả theo keyword

---

### TC05: Gửi Feedback cho Finding

**Pre-condition:** Có findings trong bảng

**Steps:**
1. Nhấn **"Feedback"** trên finding đầu tiên
2. Modal hiện lên với description đúng của finding đó
3. Chọn Action = `MODIFY`
4. Nhập comment
5. Nhấn **"Submit"**

**Expected:**
- Modal tự đóng
- API trả về `{"status": "feedback_recorded"}`
- Finding status cập nhật từ `OPEN` → `IN_PROGRESS`

---

### TC06: Tải xuống báo cáo

**Pre-condition:** Pipeline đã chạy xong

**Steps:**
1. Nhấn **"Download"** cạnh `Issue Log (XLSX)`

**Expected:**
- Trình duyệt tải file `issue_log_{session_id}.xlsx`
- Mở file: có bảng Excel chuẩn với cột severity, description, status

---

## 10. Edge cases (EC01–EC07)

### EC01: Backend offline — Mock Mode

**Tình huống:** Frontend bật, backend tắt hoặc crash

**Expected:**
- TopBar hiển thị `Offline` và `(Mock Mode)`
- Giao diện vẫn hoạt động với dữ liệu mock
- Người dùng tạo được session mock, xem findings giả lập — không trắng màn hình

---

### EC02: File vượt dung lượng (413)

**Tình huống:** Upload file > `MAX_FILE_SIZE_MB` (mặc định 50MB)

**Test:** Dùng file `sample_audit_documents/edge_cases/Oversize_Attachment.txt`

**Expected:**
- Backend trả về HTTP 413
- Frontend hiển thị thông báo lỗi đỏ: `Upload failed. File size too large.`

---

### EC03: Run khi chưa upload file

**Tình huống:** Tạo session xong, nhấn Run ngay

**Expected:**
- Backend trả về HTTP 404: `"No files found for this session"`
- Frontend hiển thị thông báo lỗi dưới nút Run

---

### EC04: LLM timeout hoặc hết quota

**Tình huống:** Groq API rate limit (429) hoặc timeout

**Expected:**
- Pipeline không crash — orchestrator bắt exception, dùng fallback
- `findings_count = 0` hoặc "Mock finding"
- Lỗi LLM được ghi vào `changelog` trong response

---

### EC05: Định dạng file không hỗ trợ

**Tình huống:** Upload file `.exe`, `.rar`, `.zip`

**Expected:**
- Backend nhận file, gán format = `TXT` hoặc `UNKNOWN`
- File không đưa vào pipeline AI
- Upload response ghi chú format không hỗ trợ
- Các file hợp lệ khác vẫn xử lý bình thường

---

### EC06: Thiếu Tesseract OCR

**Tình huống:** Upload ảnh scan (`.png`, `.jpg`) khi server chưa cài Tesseract

**Expected:**
- Pipeline không crash
- Extraction trả về nội dung rỗng, ghi `ocr_unavailable` vào metadata
- Findings vẫn tổng hợp từ các file khác

---

### EC07: File bị hỏng (Corrupted)

**Tình huống:** Upload file `edge_cases/Corrupted_PDF.pdf`

**Expected:**
- Backend bắt exception khi parse
- File record được lưu với status `VALID` (đã upload) nhưng extraction trả về rỗng
- Pipeline tiếp tục với các file còn lại

---

## 11. Lỗi thường gặp

### `Validation failed — INTERIM_DOC_REQUIRED`

**Nguyên nhân:** Upload nhiều request riêng lẻ → tạo nhiều bundle, mỗi bundle thiếu file.

**Fix:** Upload TẤT CẢ file trong **1 request curl duy nhất** (xem Section 7).

---

### `No files found for this session`

**Nguyên nhân:** Chưa upload hoặc session ID sai.

**Fix:** Kiểm tra `GET /api/v1/sessions/{id}/files` xem file đã có chưa.

---

### Findings chỉ là "Mock finding"

**Nguyên nhân:** `GROQ_API_KEY` rỗng hoặc backend chưa restart sau khi thêm key.

**Fix:**
1. Thêm `GROQ_API_KEY` vào `.env`
2. Restart backend (`Ctrl+C` → chạy lại `uvicorn`)
3. Tạo session mới và chạy lại pipeline

---

### Frontend không kết nối được backend (Offline)

**Fix:**
1. Xác nhận backend đang chạy: `curl http://localhost:8000/api/v1/ping`
2. Kiểm tra CORS: backend mặc định `allow_origins=["*"]`
3. Đảm bảo đúng port: backend = 8000, frontend = 5173

---

### `pytest test_pipeline.py` — RuntimeError: No test_data files found

**Fix:** Các file test_data đã có sẵn trong repo. Kiểm tra thư mục `test_data/` tồn tại và không rỗng.

---

## 12. Ghi chú vận hành

- **Restart backend = phải tạo session mới** để reload `.env`. Session cũ vẫn còn trong DB nhưng pipeline mới mới nhận đúng API key.
- **GROQ free tier** giới hạn ~30 req/min. Nếu pipeline chậm hoặc trả về mock, chờ 1 phút rồi thử lại.
- **Database:** File `audit_mvp.db` ở thư mục gốc. Xóa file này để reset toàn bộ dữ liệu.
- **Upload dir:** `uploads/{session_id}/` — chứa file gốc đã upload.
- **Output dir:** `outputs/` — chứa 5 file kết quả sau mỗi pipeline run.
- **Idempotency:** Chạy lại pipeline với cùng session không tạo duplicate findings (dùng `idempotency_key`).
- **Mock mode:** Khi không có API key, hệ thống vẫn chạy đủ pipeline — chỉ phần AI reasoning dùng fallback.
