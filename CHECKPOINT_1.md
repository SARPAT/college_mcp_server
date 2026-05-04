# CampusOS MCP — Checkpoint 1: Document Vault (Core)

> **Repo:** https://github.com/SARPAT/college_mcp_server  
> **Local folder:** `college_mcp_server/`  
> **Goal:** A working MCP server that uploads, fetches, and lists PDF documents with structured metadata. Nothing more.

---

## What checkpoint 1 is (and is not)

| In scope | Out of scope |
|---|---|
| PDF upload with metadata | OCR / text extraction |
| Exact fetch by subject + unit + type | Semantic / vector search |
| List documents (with optional filter) | ERP scraping |
| SQLite metadata store | Cloud storage (local disk only) |
| API key auth for uploaders | Web UI or dashboard |
| MCP server tested via Claude Desktop | Multi-user hosted deployment |

---

## Folder structure

```
college_mcp_server/
├── server.py              # MCP server entry point
├── db.py                  # SQLite setup and queries
├── auth.py                # API key validation, uploader identity lookup
├── config.py              # Constants, vocab lists, storage settings
├── tools/
│   ├── __init__.py
│   ├── upload.py          # upload_document tool
│   ├── fetch.py           # fetch_document tool
│   └── list_docs.py       # list_documents tool
├── storage/               # uploaded PDFs live here (gitignored)
│   └── .gitkeep
├── data/
│   └── campus.db          # SQLite database (gitignored)
├── tests/
│   ├── test_db.py
│   ├── test_auth.py
│   └── test_tools.py
├── .env                   # API keys — never committed
├── .env.example           # Template — committed, no real keys
├── requirements.txt
├── .gitignore
├── CHECKPOINT_1.md        # this file
├── ARCHITECTURE.md
└── README.md
```

---

## Tech stack

| Layer | Choice | Reason |
|---|---|---|
| MCP framework | `mcp` (official Anthropic Python SDK) | Best docs, maintained by Anthropic |
| Database | SQLite via `sqlite-utils` | Zero config, single file, enough for v1 |
| PDF handling | `pdfplumber` | Ready for checkpoint 2 OCR |
| Auth | `python-dotenv` + `.env` | Zero-infrastructure key management |
| Testing | `pytest` | Standard, works with tool functions directly |
| Python version | 3.11+ | Required by MCP SDK |

```bash
pip install mcp sqlite-utils pdfplumber python-dotenv pytest
```

---

## Data schema

### Design principles applied

- `storage_type` + `storage_ref` replace a single `file_path` — migrating from local disk to Cloudflare R2 in v2 requires zero schema changes, just a different value in these two columns.
- `semester` and `year` added as nullable — future-proofs for multiple batches using the system simultaneously.
- `status` added with default `live` — enables soft-deletion and moderation without losing the audit trail.
- `download_count` added as integer — costs nothing now, enables usage analytics later.
- `UPLOADER` is a real table, not a free-text field — prevents self-reported identity and ties every document to a verified key holder.

---

### Table: `documents`

| Column | Type | Default | Notes |
|---|---|---|---|
| `id` | TEXT (UUID) | — | Primary key |
| `subject` | TEXT | — | From controlled vocabulary |
| `unit` | INTEGER | — | 1–5 |
| `type` | TEXT | — | From controlled vocabulary |
| `uploader_id` | TEXT (UUID) | — | FK → uploaders.id |
| `description` | TEXT | NULL | Optional free text |
| `file_name` | TEXT | — | Original filename |
| `storage_type` | TEXT | `'local'` | `local`, `r2`, or `s3` |
| `storage_ref` | TEXT | — | Relative path (local) or object key (cloud) |
| `file_size_kb` | INTEGER | — | For display |
| `semester` | INTEGER | NULL | 1–8, nullable for now |
| `year` | INTEGER | NULL | e.g. 2026 |
| `status` | TEXT | `'live'` | `live`, `pending`, `removed` |
| `download_count` | INTEGER | `0` | Incremented on each fetch |
| `uploaded_at` | TEXT | — | ISO 8601 timestamp |

---

### Table: `uploaders`

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT (UUID) | Primary key |
| `name` | TEXT | Real name of the trusted uploader |
| `roll_no` | TEXT | College roll number |
| `section` | TEXT | e.g. CS-A, CS-B |
| `api_key` | TEXT | Hashed API key (store hash, never plaintext) |
| `added_at` | TEXT | ISO 8601 timestamp |

> Populate `uploaders` manually via a small CLI helper in `auth.py`.  
> `auth.py` matches the incoming key hash against `uploaders.api_key` on every upload request.

---

### Controlled vocabulary

**`subject`:**
```
CN, DBMS, OS, TOC, DAA, SE, COA, MATH, EVS, OTHER
```

**`type`:**
```
assignment, notes, pyq, lab_file, other
```

**`status`:**
```
live, pending, removed
```

**`storage_type`:**
```
local, r2, s3
```

---

## MCP tool definitions

### 1. `upload_document`

**Requires:** valid `api_key` in input.

```json
{
  "api_key": "your-key-here",
  "subject": "CN",
  "unit": 3,
  "type": "assignment",
  "description": "Unit 3 assignment on TCP/IP and UDP",
  "file_name": "cn_unit3_assignment.pdf",
  "file_base64": "<base64 encoded PDF bytes>",
  "semester": 6,
  "year": 2026
}
```

**Output:**
```json
{
  "success": true,
  "document_id": "uuid-here",
  "message": "Uploaded cn_unit3_assignment.pdf for CN Unit 3 (assignment)."
}
```

**Validation:**
- `api_key` must match a row in `uploaders` → reject if not found
- `subject`, `type` must be in controlled vocabulary
- `unit` must be integer 1–5
- PDF magic bytes (`%PDF`) must be present after base64 decode

---

### 2. `fetch_document`

**No auth required.**

```json
{ "subject": "CN", "unit": 3, "type": "assignment" }
```

**Output:**
```json
{
  "found": true,
  "documents": [
    {
      "id": "uuid-here",
      "subject": "CN",
      "unit": 3,
      "type": "assignment",
      "uploader_name": "Saransh Patel",
      "description": "Unit 3 assignment on TCP/IP and UDP",
      "file_name": "cn_unit3_assignment.pdf",
      "storage_type": "local",
      "storage_ref": "CN/unit3/cn_unit3_assignment_uuid.pdf",
      "file_size_kb": 420,
      "semester": 6,
      "year": 2026,
      "uploaded_at": "2026-04-30T14:23:00",
      "download_count": 12
    }
  ],
  "count": 1
}
```

Notes: only `status='live'` returned. `download_count` incremented on each call. Sorted newest first.

---

### 3. `list_documents`

**No auth required.**

```json
{ "subject": "CN", "type": "assignment", "semester": 6 }
```

All fields optional. Empty call returns all live documents. `storage_ref` excluded from list view.

---

## Build tasks (in order)

### Step 1 — project setup
- [ ] Clone repo and create folder structure
- [ ] Create `requirements.txt`, `.gitignore`, `.env.example`
- [ ] `pip install -r requirements.txt`

### Step 2 — `config.py`
- [ ] Define all controlled vocabulary lists
- [ ] Define `STORAGE_LOCAL_ROOT = "storage/"`
- [ ] Load and expose `UPLOAD_KEYS` from dotenv

### Step 3 — `db.py`
- [ ] `init_db()` — creates both tables
- [ ] `insert_uploader()`, `get_uploader_by_key()`
- [ ] `insert_document()`, `query_documents()`
- [ ] `increment_download(document_id)`
- [ ] Test standalone with dummy data

### Step 4 — `auth.py`
- [ ] `validate_upload_key(api_key) → uploader | None`
- [ ] `add_uploader()` — CLI helper to register trusted people
- [ ] Test valid vs invalid key

### Step 5 — `tools/upload.py`
- [ ] Key validation → vocab validation → magic byte check → save to disk → insert to DB

### Step 6 — `tools/fetch.py`
- [ ] Query with filters → increment download count → return results

### Step 7 — `tools/list_docs.py`
- [ ] Query with optional filters → return summary list

### Step 8 — `server.py`
- [ ] Register all three tools → run server

### Step 9 — integration test via Claude Desktop
- [ ] Register yourself as uploader
- [ ] Upload a real PDF end-to-end
- [ ] Fetch it back, list all documents
- [ ] Test invalid key, bad vocab, bad PDF bytes → all clean errors

---

## Definition of done

- [ ] Upload → file on disk + row in SQLite with correct metadata
- [ ] Fetch → correct metadata + `storage_ref` returned
- [ ] List → all live documents visible
- [ ] Invalid key → clean rejection
- [ ] Invalid vocab → clean error, no upload
- [ ] Bad PDF → clean error, no upload
- [ ] `download_count` increments correctly
- [ ] `status='removed'` documents invisible to readers
- [ ] `storage/`, `data/campus.db`, `.env` all gitignored

---

## Checkpoint 2 preview (do not build yet)

- `ocr_text` column added to `documents`
- `pdfplumber` extracts text on upload, stored in `ocr_text`
- `search_documents` tool: SQL `LIKE` keyword search over `ocr_text`
- ChromaDB for semantic search (stretch)
- `storage_type='r2'` migration: Cloudflare R2 replaces local disk

---

*CampusOS MCP — bringing the whole college onto a single AI-queryable interface.*
