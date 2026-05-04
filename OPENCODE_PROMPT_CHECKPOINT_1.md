# CampusOS MCP — OpenCode Prompt (Checkpoint 1)

> Paste this entire prompt into OpenCode (Go) with DeepSeek V3 Pro in your VSCode terminal.  
> This builds the complete Checkpoint 1 implementation from scratch.

---

## Prompt

```
You are helping build CampusOS MCP — an MCP server that lets students upload and retrieve college assignment PDFs through Claude.

## Project context

Repo: https://github.com/SARPAT/college_mcp_server
Local folder: college_mcp_server/
The repo currently has only a LICENSE file. Build everything from scratch.

## Your task

Set up the complete project structure and implement all code through Checkpoint 1. Do not add features beyond what is specified. Do not use FastAPI, Docker, or any web framework. Follow the spec exactly.

---

## Folder structure to create

college_mcp_server/
├── server.py
├── db.py
├── auth.py
├── config.py
├── tools/
│   ├── __init__.py
│   ├── upload.py
│   ├── fetch.py
│   └── list_docs.py
├── storage/
│   └── .gitkeep
├── data/
│   └── .gitkeep
├── tests/
│   ├── test_db.py
│   ├── test_auth.py
│   └── test_tools.py
├── .env.example
├── .gitignore
└── requirements.txt

---

## requirements.txt

mcp
sqlite-utils
pdfplumber
python-dotenv
pytest

---

## .gitignore

Must ignore: storage/, data/, .env
Never ignore: .env.example, .gitkeep files

---

## .env.example

UPLOAD_KEYS=your-api-key-here

---

## config.py

Define the following exactly:

SUBJECT_VOCAB = ["CN", "DBMS", "OS", "TOC", "DAA", "SE", "COA", "MATH", "EVS", "OTHER"]
TYPE_VOCAB    = ["assignment", "notes", "pyq", "lab_file", "other"]
STATUS_VOCAB  = ["live", "pending", "removed"]
STORAGE_TYPES = ["local", "r2", "s3"]
STORAGE_LOCAL_ROOT = "storage"

Load .env using python-dotenv. Expose UPLOAD_KEYS as a Python list split on comma.

---

## db.py

Uses sqlite-utils. Database file at data/campus.db.

### Table: documents

- id: TEXT, primary key (UUID)
- subject: TEXT, not null
- unit: INTEGER, not null
- type: TEXT, not null
- uploader_id: TEXT, not null (FK to uploaders.id)
- description: TEXT, nullable
- file_name: TEXT, not null
- storage_type: TEXT, not null, default 'local'
- storage_ref: TEXT, not null
- file_size_kb: INTEGER
- semester: INTEGER, nullable
- year: INTEGER, nullable
- status: TEXT, not null, default 'live'
- download_count: INTEGER, not null, default 0
- uploaded_at: TEXT, not null (ISO 8601)

### Table: uploaders

- id: TEXT, primary key (UUID)
- name: TEXT, not null
- roll_no: TEXT, not null
- section: TEXT, not null
- api_key: TEXT, not null (store SHA-256 hash of the key, never plaintext)
- added_at: TEXT, not null (ISO 8601)

### Functions to implement

init_db()
  Creates both tables if not exist.

insert_uploader(name, roll_no, section, api_key)
  Generates UUID for id.
  Generates a random UUID as the raw API key.
  Hashes it with SHA-256 and stores the hash.
  Returns (uploader_id, raw_key) — raw key shown once to admin, never stored.

get_uploader_by_key(api_key)
  Looks up by SHA-256 hash of the provided key.
  Returns uploader dict or None.

get_uploader_by_id(uploader_id)
  Returns uploader dict or None.

insert_document(doc_dict)
  Inserts into documents table.
  Returns document id.

query_documents(subject=None, unit=None, type=None, semester=None, status='live')
  Returns list of dicts matching all provided filters.
  Always applies status filter.

increment_download(document_id)
  Increments download_count by 1 for that id.

---

## auth.py

validate_upload_key(api_key)
  Calls get_uploader_by_key.
  Returns uploader dict or None.

add_uploader(name, roll_no, section)
  Calls insert_uploader.
  Prints the raw API key to stdout with a clear message.
  This is the CLI helper to register a trusted uploader.

When auth.py is run directly (if __name__ == '__main__'), accept name, roll_no, section
as CLI arguments (sys.argv) and call add_uploader.

---

## tools/upload.py

Implements upload_document tool logic called by server.py.

Input parameters:
  api_key: str
  subject: str
  unit: int
  type: str
  description: str (optional, default "")
  file_name: str
  file_base64: str
  semester: int (optional, default None)
  year: int (optional, default None)

Steps in order:
  1. Validate api_key via auth.validate_upload_key(). If None:
     return {"success": False, "error": "Invalid API key."}
  2. Validate subject against SUBJECT_VOCAB. If invalid:
     return error dict listing valid options.
  3. Validate unit is integer between 1 and 5 inclusive. If invalid:
     return error dict.
  4. Validate type against TYPE_VOCAB. If invalid:
     return error dict.
  5. Decode file_base64 to bytes. If decode fails:
     return error dict.
  6. Check first 4 bytes == b'%PDF'. If not:
     return {"success": False, "error": "File is not a valid PDF."}
  7. Build destination path: storage/{subject}/unit{unit}/
     Create directories if they do not exist.
  8. Generate UUID suffix.
     Save file as {subject}_{type}_unit{unit}_{uuid}.pdf
  9. storage_ref = relative path from project root
     e.g. "CN/unit3/CN_assignment_unit3_{uuid}.pdf"
  10. Call db.insert_document() with all metadata.
      uploader_id comes from the validated uploader dict.
  11. Return {"success": True, "document_id": id, "message": "...human readable..."}

Never raise exceptions to the caller.
Catch all exceptions and return error dicts.

---

## tools/fetch.py

Implements fetch_document tool logic.

Input parameters:
  subject: str (optional)
  unit: int (optional)
  type: str (optional)

Steps:
  1. Call db.query_documents(subject, unit, type, status='live')
  2. For each result, call db.increment_download(result['id'])
  3. Join uploader name via db.get_uploader_by_id() for each result
  4. Return {"found": bool, "documents": list, "count": int}
     If not found: include "message" field explaining what was searched for.

Documents in response include all columns EXCEPT the api_key hash.
Include uploader_name from the join.

---

## tools/list_docs.py

Implements list_documents tool logic.

Input parameters:
  subject: str (optional)
  type: str (optional)
  semester: int (optional)

Steps:
  1. Call db.query_documents(subject=subject, type=type, semester=semester, status='live')
  2. Return {"total": int, "documents": list}

Documents include: id, subject, unit, type, uploader_name, description,
file_size_kb, uploaded_at, download_count.
Exclude storage_ref and api_key hash from list response.

---

## server.py

Uses the official Anthropic MCP Python SDK (import mcp).

- Call db.init_db() on startup
- Register three tools: upload_document, fetch_document, list_documents
- Each tool maps directly to its function in tools/
- Tool input schemas must match the parameter definitions above exactly
- Use stdio transport
- Server name: "campus-mcp"

---

## tests/test_db.py

Write pytest tests covering:
  - init_db() creates both tables
  - insert_uploader() returns a raw key and uploader appears in lookup
  - get_uploader_by_key() returns None for a wrong key
  - insert_document() inserts and query_documents() retrieves it
  - increment_download() increments the count correctly
  - query_documents with status filter hides removed documents

Use a temporary file or in-memory database for all tests.
Never touch data/campus.db during testing.

---

## tests/test_auth.py

Write pytest tests covering:
  - validate_upload_key returns uploader dict for a valid key
  - validate_upload_key returns None for an invalid key
  - add_uploader prints a key to stdout (capture with capsys)

---

## tests/test_tools.py

Write pytest tests covering:
  - upload_document rejects invalid api_key
  - upload_document rejects invalid subject
  - upload_document rejects invalid unit (0, 6, string)
  - upload_document rejects non-PDF bytes
  - upload_document succeeds with valid inputs and a minimal valid PDF
  - fetch_document returns found=False when nothing matches
  - fetch_document returns correct document when match exists
  - list_documents returns empty list when nothing uploaded
  - list_documents returns correct count after uploads

Use this minimal valid base64 PDF for all upload tests:

JVBERi0xLjAKMSAwIG9iajw8L1R5cGUgL0NhdGFsb2cgL1BhZ2VzIDIgMCBSPj5lbmRvYmoKMiAw
IG9iajw8L1R5cGUgL1BhZ2VzIC9LaWRzIFszIDAgUl0gL0NvdW50IDE+PmVuZG9iagozIDAgb2Jq
PDwvVHlwZSAvUGFnZSAvUGFyZW50IDIgMCBSIC9NZWRpYUJveCBbMCAwIDMgM10+PmVuZG9iagp4
cmVmCjAgNAowMDAwMDAwMDAwIDY1NTM1IGYgCjAwMDAwMDAwMDkgMDAwMDAgbiAKMDAwMDAwMDA1
OCAwMDAwMCBuIAowMDAwMDAwMTE1IDAwMDAwIG4gCnRyYWlsZXI8PC9TaXplIDQgL1Jvb3QgMSAw
IF I+PgpzdGFydHhyZWYKMTkwCiUlRU9G

---

## Hard constraints

- Never raise unhandled exceptions from tool functions — always return error dicts
- Never store plaintext API keys — SHA-256 hash only, always
- Never return storage_ref in list_documents responses
- Always filter by status='live' in fetch and list unless explicitly overridden
- Create storage/ and data/ at runtime if they do not exist — never assume they exist
- All datetime values as ISO 8601 strings
- All IDs as UUID4 strings
- Python 3.11+ only
- No web framework, no HTTP server, no Docker, no FastAPI

---

## Definition of done

Run pytest tests/ and confirm all tests pass before declaring complete.
```

---

## After OpenCode finishes — manual steps

### Step 1 — register yourself as the first uploader

```bash
cd college_mcp_server
python auth.py "Your Name" "2200123" "CS-A"
```

This prints your raw API key. Copy it.

### Step 2 — create your .env file

```bash
cp .env.example .env
# then edit .env and paste your key:
# UPLOAD_KEYS=the-key-printed-above
```

### Step 3 — run the tests

```bash
pytest tests/ -v
```

All tests must pass before moving on.

### Step 4 — connect Claude Desktop

Add to your Claude Desktop config file at `~/.config/claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "campus-mcp": {
      "command": "python",
      "args": ["/absolute/path/to/college_mcp_server/server.py"]
    }
  }
}
```

Restart Claude Desktop.

### Step 5 — smoke test end-to-end

In Claude Desktop, say:

> "List all documents on the campus MCP server."

Expected response: empty list, no error.

Then upload a real PDF:

> "Upload this PDF to the campus MCP server. Subject: CN, Unit: 3, Type: assignment, API key: [your key]"

Then fetch it back:

> "Fetch the CN Unit 3 assignment from the campus MCP server."

If all three work — Checkpoint 1 is done.

---

## Notes on the prompt

**The minimal PDF base64** is a real valid PDF (190 bytes, 3 objects). Tests use it to simulate uploads without needing a real file on disk. Do not modify it.

**The prompt is over-specified intentionally.** Code models produce cleaner output when the spec leaves zero ambiguity. Every edge case is listed so DeepSeek does not improvise.

**If OpenCode stops midway**, paste this follow-up:

```
Continue from where you stopped. Do not rewrite files already created. 
Only create the remaining files and run pytest tests/ when all files are done.
```

---

*CampusOS MCP — Checkpoint 1 build prompt*
