import os
import tempfile
import pytest
import db
import auth


@pytest.fixture(autouse=True)
def setup_temp_db(monkeypatch):
    fd, tmp_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setattr(db, "DB_PATH", tmp_path)
    db.init_db()
    yield
    os.unlink(tmp_path)
    db._db = None


def test_validate_upload_key_returns_uploader_for_valid_key():
    uploader_id, raw_key = db.insert_uploader("Test User", "2200100", "CS-A")
    result = auth.validate_upload_key(raw_key)
    assert result is not None
    assert result["id"] == uploader_id


def test_validate_upload_key_returns_none_for_invalid_key():
    db.insert_uploader("Test User", "2200100", "CS-A")
    result = auth.validate_upload_key("wrong-key-here")
    assert result is None


def test_add_uploader_prints_key_to_stdout(capsys):
    uploader_id, raw_key = auth.add_uploader("Test User", "2200100", "CS-A")
    captured = capsys.readouterr()
    assert raw_key in captured.out
    assert "API Key" in captured.out
