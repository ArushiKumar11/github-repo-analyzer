# GitHub Repo Analyzer

A minimal, read-only web app that analyzes any public GitHub repository — metadata, top contributors, and commit activity — with zero frontend build steps.

## Features

- Paste any public GitHub repo URL (handles trailing slashes, `.git`, subpaths)
- Repo metadata: description, stars, forks, open issues, language, last updated
- Top 10 contributors with avatars and contribution counts
- Commit activity: commits/day, last-7-day count, daily commit chart, recent commits
- Clean error handling for bad URLs, private/missing repos, timeouts, and GitHub rate limits
- Dark/light theme, responsive single-page UI
- Optional `GITHUB_TOKEN` env var for higher API rate limits (60 → 5,000 req/hr)

## Run with Docker

```bash
docker build -t github-repo-analyzer .
docker run -p 8000:8000 github-repo-analyzer
```

With a GitHub token:

```bash
docker run -p 8000:8000 -e GITHUB_TOKEN=ghp_your_token_here github-repo-analyzer
```

Open http://localhost:8000

## Run locally

Requires Python 3.11+:

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Or with a token:

```bash
GITHUB_TOKEN=ghp_your_token_here uvicorn main:app --reload
```

## API

`GET /api/analyze?url=<github-repo-url>` returns JSON with `repo`, `contributors`, `commits`, `recent_commits`, and `rate_limit_remaining`.

## Project layout

```
main.py               # FastAPI backend: routing, GitHub API client, metrics, errors
static/index.html     # Single-page frontend (vanilla HTML/CSS/JS, no build step)
Dockerfile            # python:3.11-slim container, serves on :8000
requirements.txt      # fastapi, uvicorn, httpx
```
