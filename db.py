import uuid
import hashlib
from datetime import datetime, timezone
from sqlite_utils import Database
from config import DB_PATH

_db = None


def get_db():
    global _db
    if _db is None:
        _db = Database(DB_PATH)
    return _db


def init_db():
    db = get_db()
    db["documents"].create(
        {
            "id": str,
            "subject": str,
            "unit": int,
            "type": str,
            "uploader_id": str,
            "description": str,
            "file_name": str,
            "storage_type": str,
            "storage_ref": str,
            "file_size_kb": int,
            "semester": int,
            "year": int,
            "status": str,
            "download_count": int,
            "uploaded_at": str,
        },
        pk="id",
        not_null={"subject", "unit", "type", "uploader_id", "file_name", "storage_type", "storage_ref", "file_size_kb", "status", "download_count", "uploaded_at"},
        defaults={"status": "live", "download_count": 0, "storage_type": "local"},
        if_not_exists=True,
    )
    db["uploaders"].create(
        {
            "id": str,
            "name": str,
            "roll_no": str,
            "section": str,
            "api_key": str,
            "added_at": str,
        },
        pk="id",
        not_null={"name", "roll_no", "section", "api_key", "added_at"},
        if_not_exists=True,
    )


def insert_uploader(name, roll_no, section):
    uploader_id = str(uuid.uuid4())
    raw_key = str(uuid.uuid4())
    api_key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    db = get_db()
    db["uploaders"].insert(
        {
            "id": uploader_id,
            "name": name,
            "roll_no": roll_no,
            "section": section,
            "api_key": api_key_hash,
            "added_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    return uploader_id, raw_key


def get_uploader_by_key(api_key):
    api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    db = get_db()
    rows = list(db["uploaders"].rows_where(where="api_key = ?", where_args=[api_key_hash]))
    return rows[0] if rows else None


def get_uploader_by_id(uploader_id):
    db = get_db()
    rows = list(db["uploaders"].rows_where(where="id = ?", where_args=[uploader_id]))
    return rows[0] if rows else None


def insert_document(doc_dict):
    doc_dict.setdefault("id", str(uuid.uuid4()))
    doc_dict.setdefault("status", "live")
    doc_dict.setdefault("storage_type", "local")
    doc_dict.setdefault("download_count", 0)
    doc_dict.setdefault("uploaded_at", datetime.now(timezone.utc).isoformat())
    db = get_db()
    db["documents"].insert(doc_dict)
    return doc_dict["id"]


def query_documents(subject=None, unit=None, type=None, semester=None, status="live"):
    db = get_db()
    conditions = ["status = ?"]
    params = [status]
    if subject:
        conditions.append("subject = ?")
        params.append(subject)
    if unit is not None:
        conditions.append("unit = ?")
        params.append(unit)
    if type:
        conditions.append("type = ?")
        params.append(type)
    if semester is not None:
        conditions.append("semester = ?")
        params.append(semester)
    where = " AND ".join(conditions)
    rows = list(db["documents"].rows_where(where=where, where_args=params))
    return rows


def increment_download(document_id):
    db = get_db()
    db.execute(
        "UPDATE documents SET download_count = download_count + 1 WHERE id = ?",
        [document_id],
    )
