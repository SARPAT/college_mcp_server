import os
import tempfile
import pytest
import db


@pytest.fixture(autouse=True)
def setup_temp_db(monkeypatch):
    fd, tmp_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setattr(db, "DB_PATH", tmp_path)
    db.init_db()
    yield
    os.unlink(tmp_path)
    db._db = None


def test_init_db_creates_both_tables():
    database = db.get_db()
    tables = database.table_names()
    assert "documents" in tables
    assert "uploaders" in tables


def test_insert_uploader_returns_raw_key():
    uploader_id, raw_key = db.insert_uploader("Test User", "2200100", "CS-A")
    assert isinstance(uploader_id, str)
    assert isinstance(raw_key, str)
    assert len(uploader_id) > 0
    assert len(raw_key) > 0


def test_get_uploader_by_key_returns_none_for_wrong_key():
    db.insert_uploader("Test User", "2200100", "CS-A")
    result = db.get_uploader_by_key("nonexistent-key")
    assert result is None


def test_get_uploader_by_key_returns_uploader_for_valid_key():
    uploader_id, raw_key = db.insert_uploader("Test User", "2200100", "CS-A")
    result = db.get_uploader_by_key(raw_key)
    assert result is not None
    assert result["id"] == uploader_id
    assert result["name"] == "Test User"


def test_get_uploader_by_id_returns_correct_uploader():
    uploader_id, raw_key = db.insert_uploader("Test User", "2200100", "CS-A")
    result = db.get_uploader_by_id(uploader_id)
    assert result is not None
    assert result["name"] == "Test User"
    assert result["roll_no"] == "2200100"


def test_insert_and_query_document():
    uploader_id, _ = db.insert_uploader("Test User", "2200100", "CS-A")
    doc_id = db.insert_document(
        {
            "subject": "CN",
            "unit": 3,
            "type": "assignment",
            "uploader_id": uploader_id,
            "description": "Test doc",
            "file_name": "test.pdf",
            "storage_type": "local",
            "storage_ref": "CN/unit3/test.pdf",
            "file_size_kb": 42,
            "semester": 6,
            "year": 2026,
        }
    )
    results = db.query_documents(subject="CN")
    assert len(results) == 1
    assert results[0]["id"] == doc_id
    assert results[0]["subject"] == "CN"


def test_increment_download():
    uploader_id, _ = db.insert_uploader("Test User", "2200100", "CS-A")
    doc_id = db.insert_document(
        {
            "subject": "CN",
            "unit": 3,
            "type": "assignment",
            "uploader_id": uploader_id,
            "description": "Test doc",
            "file_name": "test.pdf",
            "storage_type": "local",
            "storage_ref": "CN/unit3/test.pdf",
            "file_size_kb": 42,
        }
    )
    db.increment_download(doc_id)
    db.increment_download(doc_id)
    results = db.query_documents(subject="CN")
    assert results[0]["download_count"] == 2


def test_query_documents_hides_removed():
    uploader_id, _ = db.insert_uploader("Test User", "2200100", "CS-A")
    db.insert_document(
        {
            "subject": "CN",
            "unit": 3,
            "type": "assignment",
            "uploader_id": uploader_id,
            "description": "Removed doc",
            "file_name": "bad.pdf",
            "storage_type": "local",
            "storage_ref": "CN/unit3/bad.pdf",
            "file_size_kb": 10,
            "status": "removed",
        }
    )
    db.insert_document(
        {
            "subject": "CN",
            "unit": 4,
            "type": "assignment",
            "uploader_id": uploader_id,
            "description": "Live doc",
            "file_name": "good.pdf",
            "storage_type": "local",
            "storage_ref": "CN/unit4/good.pdf",
            "file_size_kb": 20,
            "status": "live",
        }
    )
    results = db.query_documents(subject="CN")
    assert len(results) == 1
    assert results[0]["description"] == "Live doc"


def test_query_documents_with_multiple_filters():
    uploader_id, _ = db.insert_uploader("Test User", "2200100", "CS-A")
    db.insert_document(
        {
            "subject": "CN",
            "unit": 1,
            "type": "assignment",
            "uploader_id": uploader_id,
            "description": "CN unit 1",
            "file_name": "cn1.pdf",
            "storage_type": "local",
            "storage_ref": "CN/unit1/cn1.pdf",
            "file_size_kb": 10,
        }
    )
    db.insert_document(
        {
            "subject": "OS",
            "unit": 2,
            "type": "notes",
            "uploader_id": uploader_id,
            "description": "OS notes",
            "file_name": "os_notes.pdf",
            "storage_type": "local",
            "storage_ref": "OS/unit2/os_notes.pdf",
            "file_size_kb": 15,
        }
    )
    results = db.query_documents(subject="CN", unit=1, type="assignment")
    assert len(results) == 1
    assert results[0]["subject"] == "CN"
