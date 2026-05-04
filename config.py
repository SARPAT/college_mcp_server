import os
from dotenv import load_dotenv

load_dotenv()

SUBJECT_VOCAB = ["CN", "DBMS", "OS", "TOC", "DAA", "SE", "COA", "MATH", "EVS", "OTHER"]
TYPE_VOCAB = ["assignment", "notes", "pyq", "lab_file", "other"]
STATUS_VOCAB = ["live", "pending", "removed"]
STORAGE_TYPES = ["local", "r2", "s3"]

STORAGE_LOCAL_ROOT = "storage"
DB_PATH = os.getenv("DB_PATH", "data/campus.db")

_raw = os.getenv("UPLOAD_KEYS", "")
UPLOAD_KEYS = [k.strip() for k in _raw.split(",") if k.strip()]
