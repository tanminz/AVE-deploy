"""
AVE Audit Hub — Test Suite
==========================
Chạy: pytest test_suite.py -v --tb=short
Yêu cầu: backend đang chạy tại http://localhost:8000
"""

import asyncio
from pathlib import Path

import httpx
import pytest

BASE_URL = "http://localhost:8000/api/v1"
SAMPLE_DIR = Path("sample_audit_documents")
EDGE_DIR = SAMPLE_DIR / "edge_cases"

# ---------------------------------------------------------------------------
# File sets
# ---------------------------------------------------------------------------

# Tất cả file cần thiết cho full pipeline (stage=BOTH)
# Upload trong 1 request duy nhất — tách request sẽ fail validation
FULL_PIPELINE_FILES = [
    # INTERIM — bắt buộc: ít nhất 1 DOCX/PDF + 1 XLSX/CSV
    SAMPLE_DIR / "INTERIM" / "sop_procurement.docx",
    SAMPLE_DIR / "INTERIM" / "policy_internal.docx",
    SAMPLE_DIR / "INTERIM" / "walkthrough_notes.pdf",
    SAMPLE_DIR / "INTERIM" / "risk_matrix.xlsx",
    SAMPLE_DIR / "INTERIM" / "test_of_controls.xlsx",
    SAMPLE_DIR / "INTERIM" / "Journal_Entries_Interim.csv",
    # FIELDWORK — bắt buộc: ít nhất 1 XLSX + 1 PDF/IMAGE
    SAMPLE_DIR / "FIELDWORK" / "trial_balance.xlsx",
    SAMPLE_DIR / "FIELDWORK" / "lead_schedule.xlsx",
    SAMPLE_DIR / "FIELDWORK" / "reconciliation.xlsx",
    SAMPLE_DIR / "FIELDWORK" / "bank_statement.pdf",
    SAMPLE_DIR / "FIELDWORK" / "inventory_count.png",
    # Thêm để tăng độ phủ anomaly detection
    SAMPLE_DIR / "FIELDWORK" / "Ageing.csv",
    SAMPLE_DIR / "FIELDWORK" / "Journal_Entries_Fieldwork.csv",
]

# File dùng cho test INTERIM-only (subset nhỏ hơn)
INTERIM_ONLY_FILES = [
    SAMPLE_DIR / "INTERIM" / "sop_procurement.docx",
    SAMPLE_DIR / "INTERIM" / "walkthrough_notes.pdf",
    SAMPLE_DIR / "INTERIM" / "risk_matrix.xlsx",
    SAMPLE_DIR / "INTERIM" / "Journal_Entries_Interim.csv",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_file_payload(paths: list[Path]) -> list[tuple]:
    """Tạo multipart payload từ danh sách đường dẫn file."""
    payload = []
    for path in paths:
        if path.exists():
            payload.append(("files", (path.name, path.read_bytes())))
    return payload


async def _create_session(client: httpx.AsyncClient) -> str:
    resp = await client.post(f"{BASE_URL}/sessions")
    resp.raise_for_status()
    return resp.json()["session_id"]


async def _upload(client: httpx.AsyncClient, session_id: str, paths: list[Path]) -> dict:
    files = _build_file_payload(paths)
    assert files, f"Không tìm thấy file nào trong: {paths}"
    resp = await client.post(f"{BASE_URL}/sessions/{session_id}/upload", files=files)
    resp.raise_for_status()
    return resp.json()


async def _run(client: httpx.AsyncClient, session_id: str, stage: str = "BOTH") -> dict:
    resp = await client.post(
        f"{BASE_URL}/sessions/{session_id}/run",
        data={"stage": stage},
    )
    return resp  # trả về response thô để test cả trường hợp lỗi


# ===========================================================================
# TC01 — Khởi tạo session
# ===========================================================================

@pytest.mark.asyncio
async def test_TC01_create_session():
    """Session mới phải trả về session_id 8 ký tự và status=created."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(f"{BASE_URL}/sessions")
        assert resp.status_code == 200
        data = resp.json()
        assert "session_id" in data
        assert len(data["session_id"]) == 8
        assert data["status"] == "created"


# ===========================================================================
# TC02 — Upload hồ sơ kiểm toán
# ===========================================================================

@pytest.mark.asyncio
async def test_TC02_upload_valid_files():
    """Upload 13 file hợp lệ — tất cả VALID, validation errors = 0."""
    async with httpx.AsyncClient(timeout=60) as client:
        session_id = await _create_session(client)
        data = await _upload(client, session_id, FULL_PIPELINE_FILES)

        uploaded = data["files"]
        assert len(uploaded) == len([p for p in FULL_PIPELINE_FILES if p.exists()]), \
            "Số file upload phải khớp với số file trên disk"

        for f in uploaded:
            assert f["status"] == "VALID", f"{f['filename']} không VALID: {f['status']}"

        errors = (data.get("validation") or {}).get("errors", [])
        assert errors == [], f"Validation errors không mong muốn: {errors}"

        formats = {f["format"] for f in uploaded}
        assert "DOCX" in formats
        assert "XLSX" in formats
        assert "PDF" in formats
        assert "CSV" in formats
        assert "IMAGE" in formats


# ===========================================================================
# TC03 — Full pipeline BOTH
# ===========================================================================

@pytest.mark.asyncio
async def test_TC03_full_pipeline_both():
    """Pipeline stage=BOTH phải hoàn thành với findings, anomalies, output files."""
    async with httpx.AsyncClient(timeout=180) as client:
        session_id = await _create_session(client)
        await _upload(client, session_id, FULL_PIPELINE_FILES)

        resp = await _run(client, session_id, stage="BOTH")
        assert resp.status_code == 200, f"Pipeline lỗi: {resp.text}"
        result = resp.json()

        # Số liệu cơ bản
        assert result["findings_count"] >= 1, "Phải có ít nhất 1 finding"
        assert result["anomalies_count"] >= 0
        assert result["consolidated_count"] >= 0

        # Output files phải được sinh ra
        output_paths = result.get("output_paths") or {}
        assert output_paths.get("issue_log"), "Thiếu issue_log output"
        assert output_paths.get("memo"), "Thiếu memo output"
        assert output_paths.get("risk_register"), "Thiếu risk_register output"
        assert output_paths.get("evidence_pdf"), "Thiếu evidence_pdf output"
        assert output_paths.get("versioned_notes"), "Thiếu versioned_notes output"

        # Tasks phải tồn tại
        tasks = result.get("audit_tasks") or []
        assert len(tasks) >= 9, f"Phải có ít nhất 9 tasks, thực tế: {len(tasks)}"

        # Tất cả tasks chính phải COMPLETED
        completed = {t["task_type"] for t in tasks if t["status"] == "COMPLETED"}
        required_tasks = {
            "EXTRACT_DOCUMENTS", "NORMALIZE_TABLES", "ANOMALY_DETECTION",
            "AUDIT_REASONING", "CONSOLIDATION", "GENERATE_OUTPUTS",
        }
        missing = required_tasks - completed
        assert not missing, f"Tasks chưa COMPLETED: {missing}"


# ===========================================================================
# TC04 — Findings và evidence links
# ===========================================================================

@pytest.mark.asyncio
async def test_TC04_findings_detail():
    """Findings phải có đủ trường và finding CRITICAL reconciliation phải xuất hiện."""
    async with httpx.AsyncClient(timeout=180) as client:
        session_id = await _create_session(client)
        await _upload(client, session_id, FULL_PIPELINE_FILES)
        run_resp = await _run(client, session_id, stage="BOTH")
        assert run_resp.status_code == 200

        resp = await client.get(f"{BASE_URL}/sessions/{session_id}/findings")
        assert resp.status_code == 200
        findings = resp.json()
        assert len(findings) >= 1

        for f in findings:
            assert "id" in f
            assert "description" in f
            assert "severity" in f
            assert f["severity"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
            assert "confidence_score" in f
            assert 0.0 <= float(f["confidence_score"]) <= 1.0
            assert "stage" in f

        # Finding reconciliation difference phải xuất hiện
        descriptions = [f["description"].lower() for f in findings]
        has_recon = any("reconciliation" in d or "difference" in d for d in descriptions)
        assert has_recon, "Phải có finding reconciliation difference từ dữ liệu mẫu"


# ===========================================================================
# TC05 — Feedback
# ===========================================================================

@pytest.mark.asyncio
async def test_TC05_submit_feedback():
    """Submit feedback ACCEPT cho finding đầu tiên — phải trả về feedback_recorded."""
    async with httpx.AsyncClient(timeout=180) as client:
        session_id = await _create_session(client)
        await _upload(client, session_id, FULL_PIPELINE_FILES)
        run_resp = await _run(client, session_id, stage="BOTH")
        assert run_resp.status_code == 200

        findings_resp = await client.get(f"{BASE_URL}/sessions/{session_id}/findings")
        findings = findings_resp.json()
        assert findings, "Cần có finding để test feedback"

        finding_id = findings[0]["id"]
        resp = await client.post(
            f"{BASE_URL}/findings/{finding_id}/feedback",
            data={"action": "ACCEPT", "comment": "Đã kiểm tra chứng từ gốc, số liệu hợp lý."},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "feedback_recorded"
        assert data["finding_id"] == finding_id
        assert data["action"] == "ACCEPT"
        assert "feedback_id" in data


# ===========================================================================
# TC06 — Download output files
# ===========================================================================

@pytest.mark.asyncio
async def test_TC06_download_outputs():
    """Tất cả 5 loại output phải download được và có nội dung."""
    async with httpx.AsyncClient(timeout=180) as client:
        session_id = await _create_session(client)
        await _upload(client, session_id, FULL_PIPELINE_FILES)
        run_resp = await _run(client, session_id, stage="BOTH")
        assert run_resp.status_code == 200

        download_types = ["issue_log", "memo", "risk_register", "evidence_pdf", "versioned_notes"]
        for dtype in download_types:
            resp = await client.get(f"{BASE_URL}/sessions/{session_id}/download/{dtype}")
            assert resp.status_code == 200, f"Download {dtype} thất bại: {resp.status_code}"
            assert len(resp.content) > 0, f"File {dtype} rỗng"


# ===========================================================================
# EC01 — Run khi chưa upload file
# ===========================================================================

@pytest.mark.asyncio
async def test_EC01_run_without_files():
    """Run ngay sau khi tạo session (không upload) phải trả về 404."""
    async with httpx.AsyncClient(timeout=30) as client:
        session_id = await _create_session(client)
        resp = await _run(client, session_id, stage="BOTH")
        assert resp.status_code == 404, \
            f"Expected 404, got {resp.status_code}: {resp.text}"


# ===========================================================================
# EC02 — Upload nhiều request → validation fail khi run
# ===========================================================================

@pytest.mark.asyncio
async def test_EC02_split_upload_causes_validation_error():
    """
    Upload file INTERIM và FIELDWORK trong 2 request riêng lẻ tạo ra 2 bundle.
    Validator kiểm tra từng bundle → mỗi bundle thiếu file → run phải trả về 400.
    """
    async with httpx.AsyncClient(timeout=60) as client:
        session_id = await _create_session(client)

        # Request 1: chỉ INTERIM
        files1 = _build_file_payload([
            SAMPLE_DIR / "INTERIM" / "sop_procurement.docx",
            SAMPLE_DIR / "INTERIM" / "risk_matrix.xlsx",
        ])
        resp1 = await client.post(f"{BASE_URL}/sessions/{session_id}/upload", files=files1)
        assert resp1.status_code == 200

        # Request 2: chỉ FIELDWORK — tạo bundle mới, riêng biệt
        files2 = _build_file_payload([
            SAMPLE_DIR / "FIELDWORK" / "trial_balance.xlsx",
            SAMPLE_DIR / "FIELDWORK" / "bank_statement.pdf",
        ])
        resp2 = await client.post(f"{BASE_URL}/sessions/{session_id}/upload", files=files2)
        assert resp2.status_code == 200

        # Run phải fail vì mỗi bundle thiếu file bắt buộc
        resp = await _run(client, session_id, stage="BOTH")
        assert resp.status_code == 400, \
            f"Expected 400 validation error, got {resp.status_code}"
        detail = resp.json().get("detail", {})
        assert "errors" in detail or "Validation" in str(detail)


# ===========================================================================
# EC03 — Upload file PDF bị hỏng
# ===========================================================================

@pytest.mark.asyncio
async def test_EC03_corrupted_pdf_does_not_crash():
    """
    File PDF hỏng phải được upload thành công (status=VALID).
    Pipeline không crash — extraction trả về rỗng và tiếp tục với file khác.
    """
    corrupted = EDGE_DIR / "Corrupted_PDF.pdf"
    if not corrupted.exists():
        pytest.skip("Không tìm thấy Corrupted_PDF.pdf")

    async with httpx.AsyncClient(timeout=180) as client:
        session_id = await _create_session(client)

        # Upload file hỏng + đủ file hợp lệ để qua validation
        paths = FULL_PIPELINE_FILES + [corrupted]
        data = await _upload(client, session_id, paths)
        uploaded_names = [f["filename"] for f in data["files"]]
        assert "Corrupted_PDF.pdf" in uploaded_names

        # Pipeline phải chạy xong không crash
        resp = await _run(client, session_id, stage="BOTH")
        assert resp.status_code == 200, \
            f"Pipeline crash khi gặp file hỏng: {resp.text[:300]}"


# ===========================================================================
# EC04 — Upload CSV thiếu cột
# ===========================================================================

@pytest.mark.asyncio
async def test_EC04_missing_columns_csv_does_not_crash():
    """
    CSV thiếu cột schema → detect_table_schema trả về OTHER.
    Pipeline không crash, normalize bỏ qua cột thiếu.
    """
    bad_csv = EDGE_DIR / "Trial_Balance_Missing_Columns.csv"
    if not bad_csv.exists():
        pytest.skip("Không tìm thấy Trial_Balance_Missing_Columns.csv")

    async with httpx.AsyncClient(timeout=180) as client:
        session_id = await _create_session(client)
        paths = FULL_PIPELINE_FILES + [bad_csv]
        await _upload(client, session_id, paths)

        resp = await _run(client, session_id, stage="BOTH")
        assert resp.status_code == 200, \
            f"Pipeline crash khi gặp CSV thiếu cột: {resp.text[:300]}"


# ===========================================================================
# EC05 — Upload CSV lỗi dữ liệu (journal entries có lỗi)
# ===========================================================================

@pytest.mark.asyncio
async def test_EC05_journal_with_errors_does_not_crash():
    """
    Journal entries CSV có dữ liệu lỗi (số âm, thiếu ngày, v.v.).
    Anomaly detector phải xử lý được, pipeline không crash.
    """
    bad_journal = EDGE_DIR / "Journal_With_Errors.csv"
    if not bad_journal.exists():
        pytest.skip("Không tìm thấy Journal_With_Errors.csv")

    async with httpx.AsyncClient(timeout=180) as client:
        session_id = await _create_session(client)
        paths = FULL_PIPELINE_FILES + [bad_journal]
        await _upload(client, session_id, paths)

        resp = await _run(client, session_id, stage="BOTH")
        assert resp.status_code == 200, \
            f"Pipeline crash khi gặp journal lỗi: {resp.text[:300]}"


# ===========================================================================
# EC06 — Session ID không tồn tại
# ===========================================================================

@pytest.mark.asyncio
async def test_EC06_invalid_session_id():
    """Session ID không tồn tại → GET phải trả về 404."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{BASE_URL}/sessions/xxxxxxxx")
        assert resp.status_code == 404


# ===========================================================================
# EC07 — Pipeline INTERIM-only (không cần file FIELDWORK)
# ===========================================================================

@pytest.mark.asyncio
async def test_EC07_interim_only_stage():
    """
    Stage=INTERIM không yêu cầu file FIELDWORK.
    Upload chỉ file INTERIM → run INTERIM → phải pass không lỗi validation.
    """
    async with httpx.AsyncClient(timeout=180) as client:
        session_id = await _create_session(client)
        await _upload(client, session_id, INTERIM_ONLY_FILES)

        resp = await _run(client, session_id, stage="INTERIM")
        assert resp.status_code == 200, \
            f"INTERIM-only pipeline thất bại: {resp.text[:300]}"
        result = resp.json()
        assert result.get("findings_count") is not None


# ===========================================================================
# Standalone runner
# ===========================================================================

if __name__ == "__main__":
    asyncio.run(test_TC03_full_pipeline_both())
