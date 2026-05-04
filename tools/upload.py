import os
import base64
import uuid
from config import SUBJECT_VOCAB, TYPE_VOCAB, STORAGE_LOCAL_ROOT
import db
import auth


def upload_document(
    api_key: str,
    subject: str,
    unit: int,
    type: str,
    description: str = "",
    file_name: str = "",
    file_base64: str = "",
    semester: int = None,
    year: int = None,
):
    uploader = auth.validate_upload_key(api_key)
    if uploader is None:
        return {"success": False, "error": "Invalid API key."}

    subject_upper = subject.upper()
    if subject_upper not in SUBJECT_VOCAB:
        return {
            "success": False,
            "error": f"Invalid subject '{subject}'. Valid options: {', '.join(SUBJECT_VOCAB)}",
        }

    if not isinstance(unit, int) or unit < 1 or unit > 5:
        return {"success": False, "error": "Unit must be an integer between 1 and 5."}

    if type not in TYPE_VOCAB:
        return {
            "success": False,
            "error": f"Invalid type '{type}'. Valid options: {', '.join(TYPE_VOCAB)}",
        }

    try:
        file_bytes = base64.b64decode(file_base64)
    except Exception:
        return {"success": False, "error": "Failed to decode base64 file data."}

    if file_bytes[:4] != b"%PDF":
        return {"success": False, "error": "File is not a valid PDF."}

    file_size_kb = len(file_bytes) // 1024
    file_uuid = str(uuid.uuid4())[:8]

    dest_dir = os.path.join(STORAGE_LOCAL_ROOT, subject_upper, f"unit{unit}")
    os.makedirs(dest_dir, exist_ok=True)

    saved_name = f"{subject_upper}_{type}_unit{unit}_{file_uuid}.pdf"
    dest_path = os.path.join(dest_dir, saved_name)
    try:
        with open(dest_path, "wb") as f:
            f.write(file_bytes)
    except Exception as e:
        return {"success": False, "error": f"Failed to save file: {str(e)}"}

    storage_ref = f"{subject_upper}/unit{unit}/{saved_name}"

    try:
        doc_id = db.insert_document(
            {
                "subject": subject_upper,
                "unit": unit,
                "type": type,
                "uploader_id": uploader["id"],
                "description": description,
                "file_name": file_name,
                "storage_type": "local",
                "storage_ref": storage_ref,
                "file_size_kb": file_size_kb,
                "semester": semester,
                "year": year,
            }
        )
    except Exception as e:
        try:
            os.remove(dest_path)
        except Exception:
            pass
        return {"success": False, "error": f"Failed to insert document record: {str(e)}"}

    return {
        "success": True,
        "document_id": doc_id,
        "message": f"Uploaded {file_name} for {subject_upper} Unit {unit} ({type}).",
    }
