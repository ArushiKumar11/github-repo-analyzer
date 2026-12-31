# GitHub Repo Analyzer — Plan

> **Status:** Implemented. This document describes the original plan; the shipped
> app additionally includes commit-activity metrics, a TTL cache, partial-failure
> warnings, deterministic repository insights, Markdown export, and automated tests.
> See README.md for the current feature set.

A minimal, read-only web app that analyzes a public GitHub repository and displays metadata, contributors, and commit activity.

## Tech Stack

- **Backend:** Python 3.11, FastAPI, httpx (async HTTP client)
- **Frontend:** Single-page vanilla HTML/CSS/JS in `static/index.html` — no npm, no build step
- **Deployment:** Single `Dockerfile`, container serves API + static files on port 8000
- **GitHub API:** `api.github.com`, unauthenticated by default; optional `GITHUB_TOKEN` env var for higher rate limits

## File Layout (4 files)

```
├── main.py            # FastAPI app: routes, GitHub API client, error handling
├── static/index.html  # SPA: input form + results rendering (inline CSS/JS)
├── Dockerfile         # python:3.11-slim, pip install, uvicorn on :8000
└── requirements.txt   # fastapi, uvicorn, httpx
```

## API Endpoints (in main.py)

| Endpoint | Purpose |
|---|---|
| `GET /` | Serve `static/index.html` |
| `GET /api/analyze?url=<github-url>` | Parse URL → fetch repo, contributors, commits → return JSON |

## Implementation Notes

### 1. URL Parsing
- Accept forms like `github.com/owner/repo`, `https://github.com/owner/repo`, trailing `/`, and `.git` suffix.
- Regex: `github\.com[:/]+([^/]+)/([^/#?]+)` then strip `.git` and trailing slash from the repo segment.
- Reject non-GitHub hosts and missing segments → `400 Bad Request` with a clear message.

### 2. Data to Fetch (GitHub REST API)
- `GET /repos/{owner}/{repo}` → name, description, stars, forks, open_issues_count, language, updated_at, html_url
- `GET /repos/{owner}/{repo}/contributors?per_page=10` → top contributors (login, avatar_url, contributions)
- `GET /repos/{owner}/{repo}/commits?per_page=30` → recent commits (date, message, author); derive commit frequency (commits/day over the window, commits in last 7 days)

### 3. Commit Metrics
From the commits response, compute client-side or server-side:
- Total commits in fetched window
- Commits in last 7 / 30 days
- Average commits per week
- Most recent commit date + author

### 4. Error Handling
- **Invalid URL:** `400` with "Invalid GitHub repository URL"
- **404 / private repo:** `404` with "Repository not found or is private"
- **Timeouts:** httpx timeout ~10s → `504` "GitHub API request timed out"
- **Rate limits:** check `X-RateLimit-Remaining: 0` or HTTP 403/429 → `429` with reset time from `X-RateLimit-Reset` header
- **Generic upstream errors:** pass through a sanitized `502`
- Frontend displays errors inline in a styled message box.

### 5. Auth (optional)
- If `GITHUB_TOKEN` env var is set, send `Authorization: Bearer <token>` header on all requests (raises limit from 60 to 5,000 req/hr).
- Never log or expose the token; document it in Dockerfile comment / README snippet.

### 6. Frontend (static/index.html)
- Single file with embedded `<style>` and `<script>`.
- Input + "Analyze" button → `fetch('/api/analyze?url=...')`.
- Loading spinner, then render cards: repo metadata, contributor list (avatars), commit activity summary.
- Handle non-200 responses and show `detail` message from backend.

## Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Out of Scope

- No database, no caching beyond in-memory dict (optional, keep simple)
- No auth for the app itself (public repos only)
- No write operations, no repo cloning
