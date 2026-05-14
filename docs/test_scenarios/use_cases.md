# AVE Audit Hub — Use Cases

Tài liệu này mô tả các tình huống thực tế mà kiểm toán viên sử dụng hệ thống AVE.  
File mẫu nằm trong `test_files/` và `sample_audit_documents/`.

---

## UC01 — Kiểm toán sơ bộ: Đánh giá quy trình và kiểm soát nội bộ

**Mô tả:** Kiểm toán viên thu thập tài liệu mô tả quy trình (SOP, policy, walkthrough) và kiểm tra xem thiết kế kiểm soát nội bộ có phù hợp không, kết quả test kiểm soát có phát hiện điểm yếu nào không.

**Actor:** Kiểm toán viên (Auditor)

**File cần upload** (từ `test_files/02_interim_only/`):

| File | Nội dung |
|------|---------|
| `sop_procurement.docx` | Quy trình mua hàng 6 bước |
| `policy_internal.docx` | Chính sách nội bộ (ngưỡng phê duyệt, số báo giá) |
| `walkthrough_notes.pdf` | Ghi chép quan sát thực tế quy trình |
| `risk_matrix.xlsx` | Ma trận rủi ro–kiểm soát |
| `test_of_controls.xlsx` | Kết quả test 3 kiểm soát (1 DEFICIENT) |
| `Journal_Entries_Interim.csv` | Dữ liệu giao dịch giữa kỳ |

**Luồng thực thi:**
1. Tạo Session mới
2. Upload toàn bộ 6 file trong 1 lần
3. Chọn Stage: **INTERIM** → Run Audit
4. Trong Results: xem findings liên quan đến kiểm soát DEFICIENT
5. Gửi Feedback ACCEPT/REJECT/MODIFY cho từng finding
6. Download Risk Register (XLSX) và Audit Memo (DOCX)

**Kết quả dự kiến:**
- Finding về C002 Kiểm tra hóa đơn (DEFICIENT — 5% không khớp)
- Risk register liệt kê rủi ro mua hàng không cần thiết
- Memo tường thuật điểm yếu kiểm soát và đề xuất cải thiện

---

## UC02 — Kiểm toán cuối kỳ: Phân tích số liệu và đối chiếu

**Mô tả:** Kiểm toán viên rà soát dữ liệu kế toán cuối kỳ — journal entries, trial balance, reconciliation, ageing — để phát hiện sai lệch số liệu và bút toán bất thường.

**Actor:** Kiểm toán viên (Auditor)

**File cần upload** (từ `test_files/03_fieldwork_only/`):

| File | Nội dung |
|------|---------|
| `trial_balance.xlsx` | Bảng cân đối thử cuối kỳ |
| `lead_schedule.xlsx` | Roll-forward theo từng tài khoản |
| `reconciliation.xlsx` | Đối chiếu sổ sách với ngân hàng |
| `bank_statement.pdf` | Sao kê ngân hàng |
| `Ageing.csv` | Phân tích tuổi nợ phải thu |
| `Journal_Entries_Fieldwork.csv` | Sổ nhật ký chung cuối kỳ |
| `inventory_count.png` | Ảnh biên bản kiểm kê |

**Luồng thực thi:**
1. Tạo Session mới
2. Upload 7 file trong 1 lần
3. Chọn Stage: **FIELDWORK** → Run Audit
4. Trong Results: lọc Severity = CRITICAL và HIGH
5. Xem evidence link của finding Reconciliation → trỏ về `reconciliation.xlsx`
6. Download Issue Log (XLSX) để báo cáo nội bộ

**Kết quả dự kiến:**
- Finding CRITICAL: Reconciliation difference 5,560,000
- Finding về Ageing nếu bucket 90+ vượt 20%
- Issue log có đầy đủ cột severity, description, evidence reference

---

## UC03 — Chạy toàn trình: Kết hợp INTERIM + FIELDWORK

**Mô tả:** Khi đã có đủ hồ sơ cả hai giai đoạn, kiểm toán viên chạy đánh giá tổng thể một lần — hệ thống sẽ cross-validate phát hiện từ quy trình với dữ liệu số.

**File cần upload** (từ `test_files/01_full_pipeline/` — 13 file):

Gồm toàn bộ file của UC01 + UC02.

**Luồng thực thi:**
1. Tạo Session mới
2. Upload tất cả 13 file trong 1 lần
3. Chọn Stage: **BOTH** → Run Audit
4. Xem Consolidated Findings — phát hiện nào xuất hiện ở cả INTERIM lẫn FIELDWORK
5. Xem Execution Plan để theo dõi 11 task đã chạy
6. Download toàn bộ 5 output: issue log, memo, risk register, evidence PDF, versioned notes

**Kết quả dự kiến:**
- 2–5 findings từ cả hai giai đoạn
- Ít nhất 1 consolidated finding liên kết INTERIM + FIELDWORK
- Materiality phân loại đúng (HIGHLY_MATERIAL cho reconciliation difference)

---

## UC04 — Xem lại session cũ và bổ sung feedback

**Mô tả:** Kiểm toán viên trưởng muốn mở lại session đã chạy hôm trước để review findings và ghi nhận ý kiến.

**Luồng thực thi:**
1. Vào trang chủ → nhập Session ID vào ô "Load Existing Session"
2. Hệ thống load lại danh sách findings từ DB
3. Xem lại findings, lọc theo `review_flag = true` (cần xem xét thủ công)
4. Gửi Feedback MODIFY với `corrected_value` cho finding cần điều chỉnh
5. Download Versioned Notes để xem changelog toàn bộ phiên

**Kết quả dự kiến:**
- Session load lại đúng, hiển thị findings cũ
- Feedback ghi nhận thành công (`feedback_recorded`)
- Versioned notes cập nhật timestamp feedback

---

## UC05 — Kiểm thử độ bền hệ thống với file phức tạp

**Mô tả:** Kiểm toán viên kỹ thuật muốn xác nhận hệ thống không crash khi gặp dữ liệu xấu, đồng thời vẫn xử lý được các file hợp lệ trong cùng bundle.

**File cần upload** (từ `test_files/01_full_pipeline/` + `test_files/04_edge_cases/`):

| File | Mục đích |
|------|---------|
| 13 file full pipeline | Đảm bảo pipeline chạy được |
| `Journal_With_Errors.csv` | Bút toán có debit="not-a-number", thiếu ngày |
| `Trial_Balance_Missing_Columns.csv` | Thiếu cột Balance |
| `Corrupted_PDF.pdf` | PDF binary hỏng |

**Luồng thực thi:**
1. Upload tất cả file (cả hợp lệ lẫn xấu) trong 1 lần
2. Chọn Stage: BOTH → Run Audit
3. Kiểm tra: pipeline phải hoàn thành (không HTTP 500)
4. Xem findings: phải có finding từ file hợp lệ
5. Kiểm tra changelog: ghi chú lỗi extraction cho file hỏng

**Kết quả dự kiến:**
- HTTP 200, pipeline COMPLETED
- File hỏng → extraction rỗng, không crash
- Findings vẫn xuất hiện từ các file hợp lệ

---

## UC06 — Chạy INTERIM-only khi chưa có dữ liệu cuối kỳ

**Mô tả:** Đầu đợt kiểm toán, kiểm toán viên chỉ có tài liệu interim — muốn chạy phân tích sơ bộ trước khi fieldwork bắt đầu.

**File cần upload** (từ `test_files/02_interim_only/` — 4 file):

**Luồng thực thi:**
1. Upload 4 file INTERIM trong 1 lần
2. Chọn Stage: **INTERIM** → Run Audit
3. Hệ thống không yêu cầu file FIELDWORK → không báo validation error
4. Xem findings về quy trình và kiểm soát

**Kết quả dự kiến:**
- Validation errors = 0 (INTERIM-only không cần FIELDWORK)
- Findings về kiểm soát nội bộ
- Không có finding reconciliation/ageing (chưa có dữ liệu)
