# GitHub Repo Analyzer

A minimal web app that analyzes any public GitHub repository: metadata, top contributors, commit activity, and deterministic repository insights — in a single dependency-light FastAPI service with a vanilla-JS frontend.

Link : https://www.loom.com/share/072aac43f5234c2faf0bffb7acad355d 

## Problem

Evaluating a repository quickly — is it active, who contributes, what does recent commit traffic look like — normally means opening several GitHub pages and mentally aggregating numbers. This tool fetches the GitHub REST API once and presents a consolidated, honest view, including explicit warnings when data is unavailable rather than silently showing zeros.

## Features

- Accepts public repo URLs in common forms (`https`, bare `github.com`, `.git`, subpaths, `git@` SSH style)
- Repository metadata: description, stars, forks, open issues & PRs, language, last updated
- Top 10 contributors with avatars and contribution counts
- Commit activity sampled from the 30 most recent commits: commits/day over the sampled window, last-7-day count (flagged as a lower bound when the sample is capped), zero-filled 14-day chart, recent commit list with links
- Repository Insights: up to three deterministic observations (recency, 7-day activity, contributor concentration) — clearly labeled as sampled data, not repository-wide statistics
- "Copy Markdown Summary" export with a manual-copy fallback
- In-memory 5-minute TTL cache; cached results are labeled and never show stale rate-limit quota
- Graceful handling of invalid URLs, missing/private repos, renamed repos (redirects), timeouts, GitHub rate limits vs permission errors, and partial API failures
- Dark/light theme, no frontend build step

## Stack & rationale

- **Python 3.11 + FastAPI + httpx** — async concurrency for the three GitHub API calls in one request; minimal surface area
- **Vanilla HTML/CSS/JS** (`static/index.html`) — zero npm/build tooling, fully readable in a walkthrough
- **Docker (`python:3.11-slim`)** — single-container deployment on port 8000

## Architecture

```
Browser ──GET /──> static/index.html
Browser ──GET /api/analyze?url=──> FastAPI
                                      │ parse owner/repo (regex)
                                      │ check 5-min TTL cache
                                      ├─> api.github.com/repos/{o}/{r}
                                      ├─> .../contributors?per_page=10
                                      └─> .../commits?per_page=30   (concurrent, httpx)
                                      │ derive metrics + insights inputs
                                      └─> JSON { repo, contributors, commits,
                                                  recent_commits, warnings,
                                                  data_as_of, rate_limit_remaining }
```

## Run with Docker (primary)

```bash
docker build -t github-repo-analyzer .
docker run -p 8000:8000 github-repo-analyzer
```

Open http://localhost:8000

## Local development

```bash
pip install -r requirements.txt
python -m unittest -v        # 13 offline regression tests
uvicorn main:app --reload
```

## GitHub token (optional, recommended)

Unauthenticated requests are limited to 60/hour. Set `GITHUB_TOKEN` (classic PAT, `repo` scope not required for public data) to raise the limit:

```bash
docker run -p 8000:8000 -e GITHUB_TOKEN=ghp_xxx github-repo-analyzer
# or locally:
GITHUB_TOKEN=ghp_xxx uvicorn main:app --reload
```

The token is sent only as an `Authorization` header to `api.github.com`; it is never logged or exposed. Private/internal repos are rejected with 404 even when the token could access them.

## API

`GET /api/analyze?url=<github-url>` → JSON with `repo`, `contributors`, `commits`, `recent_commits`, `warnings`, `data_as_of`, `cached`, `rate_limit_remaining`. Errors return `{"detail": "..."}` with status 400/403/404/429/502/504.

Example: `curl "http://localhost:8000/api/analyze?url=https://github.com/psf/requests"`

## Design decisions

- **Async fetch**: the three GitHub calls run concurrently via `asyncio.gather`; only repo metadata is required — contributors/commits failures degrade to `null` + warnings rather than failing the request.
- **5-minute TTL cache** keyed by `owner/repo`: repeat lookups are instant and consume no quota; incomplete results are never cached.
- **Deterministic insights**: computed in the browser from already-fetched data — no external AI calls, fully explainable.
- **Lightweight frontend**: single HTML file, inline CSS/JS, external data escaped before rendering.

## Known limitations

- Commit metrics describe a **sample of up to 30 commits**, not repository-wide history; `commits_last_7_days` is a lower bound (`+`) when the sample doesn't reach back 7 days.
- Cache is in-memory, per-container, 5-minute TTL — restarts clear it.
- GitHub API rate limits apply (60 req/hr unauthenticated); secondary/abuse limits surface as 429 with reset time.
- Partial API failures show warnings but no retry/backoff beyond the TTL window.
- No pagination — contributor and commit lists are intentionally bounded.

## Development notes

Built with AI-assisted tooling (Devin/Windsurf IDE) for implementation and review; architecture, requirements, and verification were directed manually. Code is small enough to review end-to-end: `main.py` (~240 lines), `static/index.html`, `test_main.py`, `Dockerfile`.
