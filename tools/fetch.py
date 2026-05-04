import db


def fetch_document(subject: str = None, unit: int = None, type: str = None):
    results = db.query_documents(subject=subject, unit=unit, type=type, status="live")

    if not results:
        filters = []
        if subject:
            filters.append(f"subject '{subject}'")
        if unit is not None:
            filters.append(f"unit {unit}")
        if type:
            filters.append(f"type '{type}'")
        filter_desc = ", ".join(filters) if filters else "any"
        return {
            "found": False,
            "documents": [],
            "count": 0,
            "message": f"No live documents found for {filter_desc}.",
        }

    documents = []
    for row in results:
        db.increment_download(row["id"])
        uploader = db.get_uploader_by_id(row["uploader_id"])
        doc = dict(row)
        doc["download_count"] = row["download_count"] + 1
        doc["uploader_name"] = uploader["name"] if uploader else "Unknown"
        documents.append(doc)

    return {"found": True, "documents": documents, "count": len(documents)}
