import db


def list_documents(subject: str = None, type: str = None, semester: int = None):
    results = db.query_documents(subject=subject, type=type, semester=semester, status="live")

    documents = []
    for row in results:
        uploader = db.get_uploader_by_id(row["uploader_id"])
        doc = {
            "id": row["id"],
            "subject": row["subject"],
            "unit": row["unit"],
            "type": row["type"],
            "uploader_name": uploader["name"] if uploader else "Unknown",
            "description": row["description"],
            "file_size_kb": row["file_size_kb"],
            "uploaded_at": row["uploaded_at"],
            "download_count": row["download_count"],
        }
        documents.append(doc)

    return {"total": len(documents), "documents": documents}
