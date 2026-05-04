import os
import tempfile
import shutil
import pytest
import db
from tools.upload import upload_document
from tools.fetch import fetch_document
from tools.list_docs import list_documents

MINIMAL_PDF_B64 = (
    "JVBERi0xLjAKMSAwIG9iajw8L1R5cGUgL0NhdGFsb2cgL1BhZ2VzIDIgMCBSPj5lbmRvYmoKMiAw"
    "IG9iajw8L1R5cGUgL1BhZ2VzIC9LaWRzIFszIDAgUl0gL0NvdW50IDE+PmVuZG9iagozIDAgb2Jq"
    "PDwvVHlwZSAvUGFnZSAvUGFyZW50IDIgMCBSIC9NZWRpYUJveCBbMCAwIDMgM10+PmVuZG9iagp4"
    "cmVmCjAgNAowMDAwMDAwMDAwIDY1NTM1IGYgCjAwMDAwMDAwMDkgMDAwMDAgbiAKMDAwMDAwMDA1"
    "OCAwMDAwMCBuIAowMDAwMDAwMTE1IDAwMDAwIG4gCnRyYWlsZXI8PC9TaXplIDQgL1Jvb3QgMSAw"
    "IFI+PgpzdGFydHhyZWYKMTkwCiUlRU9G"
)


@pytest.fixture(autouse=True)
def setup_temp(monkeypatch):
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setattr(db, "DB_PATH", db_path)
    db.init_db()
    from tools import upload as ul
    tmp_storage = tempfile.mkdtemp()
    monkeypatch.setattr(ul, "STORAGE_LOCAL_ROOT", tmp_storage)
    yield tmp_storage, db_path
    shutil.rmtree(tmp_storage, ignore_errors=True)
    os.unlink(db_path)
    db._db = None


def _register_uploader(name="Test User", roll_no="2200100", section="CS-A"):
    return db.insert_uploader(name, roll_no, section)


def test_upload_rejects_invalid_api_key():
    result = upload_document(
        api_key="bad-key",
        subject="CN",
        unit=3,
        type="assignment",
        file_name="test.pdf",
        file_base64=MINIMAL_PDF_B64,
    )
    assert result["success"] is False
    assert "Invalid API key" in result["error"]


def test_upload_rejects_invalid_subject():
    _, raw_key = _register_uploader()
    result = upload_document(
        api_key=raw_key,
        subject="INVALID",
        unit=3,
        type="assignment",
        file_name="test.pdf",
        file_base64=MINIMAL_PDF_B64,
    )
    assert result["success"] is False
    assert "Invalid subject" in result["error"]


def test_upload_rejects_invalid_unit_zero():
    _, raw_key = _register_uploader()
    result = upload_document(
        api_key=raw_key,
        subject="CN",
        unit=0,
        type="assignment",
        file_name="test.pdf",
        file_base64=MINIMAL_PDF_B64,
    )
    assert result["success"] is False
    assert "Unit must be" in result["error"]


def test_upload_rejects_invalid_unit_six():
    _, raw_key = _register_uploader()
    result = upload_document(
        api_key=raw_key,
        subject="CN",
        unit=6,
        type="assignment",
        file_name="test.pdf",
        file_base64=MINIMAL_PDF_B64,
    )
    assert result["success"] is False
    assert "Unit must be" in result["error"]


def test_upload_rejects_invalid_unit_string():
    _, raw_key = _register_uploader()
    result = upload_document(
        api_key=raw_key,
        subject="CN",
        unit="three",
        type="assignment",
        file_name="test.pdf",
        file_base64=MINIMAL_PDF_B64,
    )
    assert result["success"] is False
    assert "Unit must be" in result["error"]


def test_upload_rejects_non_pdf_bytes():
    _, raw_key = _register_uploader()
    import base64
    non_pdf_b64 = base64.b64encode(b"not a pdf file at all").decode()
    result = upload_document(
        api_key=raw_key,
        subject="CN",
        unit=3,
        type="assignment",
        file_name="test.pdf",
        file_base64=non_pdf_b64,
    )
    assert result["success"] is False
    assert "not a valid PDF" in result["error"]


def test_upload_succeeds_with_valid_input():
    _, raw_key = _register_uploader()
    result = upload_document(
        api_key=raw_key,
        subject="CN",
        unit=3,
        type="assignment",
        description="Test upload",
        file_name="test.pdf",
        file_base64=MINIMAL_PDF_B64,
        semester=6,
        year=2026,
    )
    assert result["success"] is True
    assert "document_id" in result
    doc_id = result["document_id"]
    results = db.query_documents(subject="CN")
    assert len(results) == 1
    assert results[0]["id"] == doc_id


def test_fetch_document_returns_empty_when_nothing_matches():
    result = fetch_document(subject="ZZ", unit=99, type="lab_file")
    assert result["found"] is False
    assert result["count"] == 0


def test_fetch_document_returns_correct_document():
    _, raw_key = _register_uploader()
    upload_document(
        api_key=raw_key,
        subject="CN",
        unit=3,
        type="assignment",
        description="Fetch test",
        file_name="fetch_test.pdf",
        file_base64=MINIMAL_PDF_B64,
        semester=6,
        year=2026,
    )
    result = fetch_document(subject="CN", unit=3, type="assignment")
    assert result["found"] is True
    assert result["count"] == 1
    doc = result["documents"][0]
    assert doc["subject"] == "CN"
    assert doc["unit"] == 3
    assert doc["type"] == "assignment"
    assert "uploader_name" in doc
    assert doc["download_count"] == 1


def test_list_documents_returns_empty_when_nothing_uploaded():
    result = list_documents()
    assert result["total"] == 0
    assert result["documents"] == []


def test_list_documents_returns_correct_count():
    _, raw_key = _register_uploader()
    upload_document(
        api_key=raw_key,
        subject="CN",
        unit=1,
        type="assignment",
        file_name="doc1.pdf",
        file_base64=MINIMAL_PDF_B64,
    )
    upload_document(
        api_key=raw_key,
        subject="OS",
        unit=2,
        type="notes",
        file_name="doc2.pdf",
        file_base64=MINIMAL_PDF_B64,
    )
    result = list_documents()
    assert result["total"] == 2
    for doc in result["documents"]:
        assert "storage_ref" not in doc
