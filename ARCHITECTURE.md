# CampusOS MCP — Architecture & Design

> Living document. Updated as each checkpoint is completed.  
> Repo: https://github.com/SARPAT/college_mcp_server

---

## Project structure

```
college_mcp_server/
├── server.py              # MCP entry point — initialises server, registers all tools
├── db.py                  # SQLite setup via sqlite-utils — init, insert, query
├── auth.py                # API key validation and uploader identity lookup
├── config.py              # Controlled vocab, storage constants, env loading
├── tools/
│   ├── __init__.py
│   ├── upload.py          # upload_document tool
│   ├── fetch.py           # fetch_document tool
│   └── list_docs.py       # list_documents tool
├── storage/               # PDFs on disk, subject/unit subfolders (gitignored)
│   └── CN/unit3/cn_unit3_assignment_<uuid>.pdf
├── data/
│   └── campus.db          # SQLite database (gitignored)
├── tests/
│   ├── test_db.py
│   ├── test_auth.py
│   └── test_tools.py
├── .env                   # API keys — never committed
├── .env.example           # Template — committed, no real keys
├── .gitignore
├── requirements.txt
├── CHECKPOINT_1.md
├── ARCHITECTURE.md        # this file
└── README.md
```

---

## Authorisation model

Two roles. No user accounts. No session management. Just API keys tied to real identities.

### Roles

| Role | Who | Can do |
|---|---|---|
| Uploader | Class representative, trusted batchmate | upload_document, fetch_document, list_documents |
| Reader | Any student with Claude Desktop connected | fetch_document, list_documents |

### How it works

Every `upload_document` call must include an `api_key`. `auth.py` hashes the incoming key and looks it up in the `uploaders` table. If found, the uploader's real identity (name, roll number, section) is attached to the document record. If not found, the upload is rejected immediately.

Readers pass no key. `fetch_document` and `list_documents` are intentionally public.

### Key management

```python
# auth.py — CLI helper
python -c "from auth import add_uploader; add_uploader('Saransh Patel', '2200123', 'CS-A')"
# prints the generated API key to share privately with that person
```

One key per trusted uploader. To revoke access: set their row to inactive or delete it — no `.env` restart needed because the source of truth is the database, not the file.

### Why a real `uploaders` table and not just `.env`

A free-text `uploader` field on the document means anyone with a valid key can claim to be anyone. With a proper `uploaders` table, every document is cryptographically tied to one verified identity. When a bad document appears, you know exactly who uploaded it.

---

## Tech stack

| Layer | Technology | Reason |
|---|---|---|
| Interface | Claude Desktop | MCP client, natural language for all users |
| MCP framework | `mcp` Python SDK (official) | Best maintained, correct tool schema handling |
| Auth | `python-dotenv` + SQLite `uploaders` table | Key storage in DB, identity verified on every call |
| Database | SQLite via `sqlite-utils` | Single file, zero config, plenty for v1 |
| File storage | Local disk v1 → Cloudflare R2 v2 | No cost at either stage |
| PDF handling | `pdfplumber` | Text extraction ready for checkpoint 2 |
| Testing | `pytest` | Standard, works directly on tool functions |
| Runtime | Python 3.11+ | Required by MCP SDK |

### What was deliberately left out

| Skipped | Reason |
|---|---|
| FastAPI / HTTP | Not needed for v1 — stdio transport is simpler |
| Docker | Adds complexity before core logic is stable |
| ChromaDB / vector search | Checkpoint 2 — don't build retrieval before upload pipeline is stable |
| Cloud storage from day one | Local disk is fine; schema is already cloud-ready via `storage_type` |

---

## Scalability decisions

These decisions were made at checkpoint 1 specifically to avoid painful migrations later.

### SQLite vs PostgreSQL

SQLite handles concurrent reads fine — 1000 students fetching and listing documents will not strain it. The bottleneck is writes: SQLite locks the entire file on write operations. For a document vault where uploads are infrequent (one upload per assignment per subject, not a continuous stream), this is acceptable. If concurrent uploads become a real problem at scale, migration to PostgreSQL is a drop-in change in `db.py` — the query interface via `sqlite-utils` maps cleanly to SQLAlchemy.

**Decision:** Stay with SQLite through checkpoint 3. Revisit if upload concurrency becomes an observed problem.

### Storage: local disk → Cloudflare R2

`file_path` as a single column would mean a migration when moving to cloud storage. Instead:

- `storage_type`: `local` | `r2` | `s3`
- `storage_ref`: relative path on disk, or object key in cloud bucket

When v2 moves to Cloudflare R2 (free tier: 10GB storage, 10M reads/month — sufficient), only the values in these columns change. The schema, queries, and tool logic are identical. The fetch tool reads `storage_type` and routes accordingly.

### Transport: stdio → SSE

stdio allows one Claude Desktop client. SSE allows unlimited concurrent clients over HTTP. The migration is roughly 3 lines changed in `server.py`. This is the mandatory change for v2 multi-user deployment.

### 1000+ students: what actually matters

| Concern | Impact | Mitigation |
|---|---|---|
| Concurrent reads | Low — SQLite reads are non-blocking | None needed in v1 |
| Concurrent uploads | Medium — SQLite write lock | Infrequent enough to be acceptable |
| Disk I/O at scale | High — local disk under heavy fetch load | Move to R2 in v2 |
| stdio transport | Hard wall — one user at a time | SSE migration in v2 |
| Storage cost | Low — PDFs are small, R2 free tier is large | Monitor usage |

---

## Schema flexibility decisions

Every column added at checkpoint 1 that isn't strictly needed today — and why it's cheaper to add now.

### `semester` and `year` (nullable)

Right now you are in 6th semester. In 6 months, other batches will use this. Without `semester`, a 1st semester student's CN Unit 3 assignment collides with a 6th semester student's CN Unit 3 assignment in every query. These columns are nullable so they don't block checkpoint 1 — but they're in the schema ready to be used.

### `status`: `live` | `pending` | `removed`

Default is `live` so checkpoint 1 requires no status logic. But once real students are uploading, you will want to remove a bad or incorrect document without deleting the row (keep the audit trail). `status='removed'` makes it invisible to readers without destroying the record. `status='pending'` gives you a future moderation queue if needed.

### `download_count`

One integer, default zero, incremented on each `fetch_document` call. Costs nothing to maintain. Answers the question "which documents are actually being used?" — critical feedback once the system is live.

### `storage_type` + `storage_ref` instead of `file_path`

Explained above under scalability. The most important schema decision in checkpoint 1.

### `uploaders` table instead of free-text uploader field

Explained above under authorisation. Second most important decision.

---

## Deployment plan

### v1 — local (checkpoint 1 and 2)

Server runs on your ThinkPad E16 via stdio, connected to Claude Desktop.

```json
// ~/.config/claude/claude_desktop_config.json  (Linux)
{
  "mcpServers": {
    "campus-mcp": {
      "command": "python",
      "args": ["/path/to/college_mcp_server/server.py"]
    }
  }
}
```

Only works while your laptop is on. Fine for building and testing.

### v2 — hosted (checkpoint 3+)

**Host:** Oracle Cloud Free Tier — ARM VM, 1GB RAM, 47GB disk, permanently free.  
**Transport:** SSE (Server-Sent Events) over HTTP — replaces stdio.  
**Storage:** Cloudflare R2 — 10GB free, 10M reads/month free.  

What changes in code for v2:
- `server.py`: switch `stdio_server()` to `sse_server()` — ~3 lines
- `tools/fetch.py`: add R2 client, route on `storage_type`
- `config.py`: add `R2_BUCKET`, `R2_ENDPOINT`, `R2_KEY` from environment
- Students update `claude_desktop_config.json` to point at the server URL

**Sign up for Oracle Free Tier now** — verification can take a few days and you want the account ready when v2 deployment begins.

---

## Key decisions log

| Decision | Choice | Reason |
|---|---|---|
| Auth source of truth | `uploaders` table in SQLite | Identity verified, not self-reported. Revoking is one DB update. |
| File storage abstraction | `storage_type` + `storage_ref` columns | Zero-migration path from local to R2. |
| Semester/year tracking | Nullable columns in schema now | Multiple batches will use this. Fix schema before data accumulates. |
| Soft deletion | `status` column, default `live` | Keep audit trail, hide bad documents from readers. |
| Usage tracking | `download_count`, default 0 | Costs nothing. Answers real questions once live. |
| SQLite concurrency | Accept write lock for v1 | Upload frequency is low. Revisit if observed. |
| stdio transport | v1 only | Mandatory SSE migration for v2 multi-user. |
| Subject/type vocab | Controlled enum lists | Free text breaks retrieval. Enforce on upload, not query. |

---

*CampusOS MCP — building the whole college onto a single AI-queryable interface, one checkpoint at a time.*
