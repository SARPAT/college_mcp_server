from mcp.server.fastmcp import FastMCP
import db
from tools.upload import upload_document as _upload_document
from tools.fetch import fetch_document as _fetch_document
from tools.list_docs import list_documents as _list_documents

server = FastMCP("campus-mcp")


@server.tool()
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
    return _upload_document(
        api_key=api_key,
        subject=subject,
        unit=unit,
        type=type,
        description=description,
        file_name=file_name,
        file_base64=file_base64,
        semester=semester,
        year=year,
    )


@server.tool()
def fetch_document(
    subject: str = None,
    unit: int = None,
    type: str = None,
):
    return _fetch_document(subject=subject, unit=unit, type=type)


@server.tool()
def list_documents(
    subject: str = None,
    type: str = None,
    semester: int = None,
):
    return _list_documents(subject=subject, type=type, semester=semester)


if __name__ == "__main__":
    db.init_db()
    server.run()
