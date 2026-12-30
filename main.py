"""GitHub Repo Analyzer — minimal FastAPI backend.

Endpoints:
  GET /                  -> serves static/index.html
  GET /api/analyze?url=  -> fetches repo metadata, contributors, and commit
                             activity from the GitHub REST API.
"""

import asyncio
import os
import re
import time
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

app = FastAPI(title="GitHub Repo Analyzer")

GITHUB_API = "https://api.github.com"
TIMEOUT = 10.0
CACHE_TTL = 300  # seconds
cache: dict[str, tuple[float, dict]] = {}
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

# Matches github.com/owner/repo, tolerating scheme, www, trailing slashes,
# .git suffix, and extra subpaths (e.g. /tree/main).
URL_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?github\.com[:/]([^/?#\s]+)/([^/?#\s]+)",
    re.IGNORECASE,
)


def parse_github_url(url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub URL. Raises HTTPException(400) on failure."""
    match = URL_RE.match(url.strip())
    if not match:
        raise HTTPException(400, "Invalid GitHub repository URL")
    owner, repo = match.group(1), match.group(2)
    repo = repo.removesuffix(".git").rstrip("/")
    # Owner must not look like a reserved path (e.g. "features", "topics").
    if not owner or not repo or repo in {"features", "topics", "collections", "marketplace", "pricing", "login", "signup"}:
        raise HTTPException(400, "Invalid GitHub repository URL")
    return owner, repo


def auth_headers() -> dict:
    """Headers required by GitHub API; adds Bearer token when GITHUB_TOKEN is set."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "github-repo-analyzer",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def handle_github_response(resp: httpx.Response, endpoint: str) -> None:
    """Map GitHub API error responses to clean HTTPExceptions."""
    # Rate limit: explicit 403/429, or remaining == 0 on any response.
    remaining = resp.headers.get("X-RateLimit-Remaining")
    if resp.status_code in (403, 429) or remaining == "0":
        reset = resp.headers.get("X-RateLimit-Reset")
        reset_at = (
            datetime.fromtimestamp(int(reset), tz=timezone.utc).isoformat()
            if reset and reset.isdigit()
            else "unknown"
        )
        raise HTTPException(
            429,
            f"GitHub API rate limit exceeded (resets at {reset_at})",
        )
    if resp.status_code == 404:
        raise HTTPException(404, f"Repository not found or private: {endpoint}")
    if resp.status_code >= 400:
        raise HTTPException(502, f"GitHub API error ({resp.status_code}) for {endpoint}")


async def fetch_json(client: httpx.AsyncClient, url: str, endpoint: str):
    """GET a GitHub API URL, raise clean errors, return (json, rate_limit_remaining)."""
    try:
        resp = await client.get(url, headers=auth_headers())
    except httpx.TimeoutException:
        raise HTTPException(504, f"GitHub API request timed out: {endpoint}")
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"GitHub API request failed: {exc}")
    handle_github_response(resp, endpoint)
    remaining = resp.headers.get("X-RateLimit-Remaining")
    return resp.json(), remaining


def commit_metrics(commits: list[dict]) -> dict:
    """Derive frequency stats from the last N commits."""
    dates = []
    author_counts: dict[str, int] = {}
    for c in commits:
        commit = c.get("commit", {})
        author = (commit.get("author") or {}).get("date") or c.get("commit", {}).get("committer", {}).get("date")
        if author:
            dates.append(datetime.fromisoformat(author.replace("Z", "+00:00")))
        name = (commit.get("author") or {}).get("name") or "unknown"
        author_counts[name] = author_counts.get(name, 0) + 1

    daily: dict[str, int] = {}
    for d in dates:
        key = d.date().isoformat()
        daily[key] = daily.get(key, 0) + 1

    span_days = max((max(dates) - min(dates)).days, 1) if dates else 0
    top_author = max(author_counts, key=author_counts.get) if author_counts else None
    week_ago = datetime.now(timezone.utc).timestamp() - 7 * 86400
    recent_7d = sum(
        1 for c in commits
        if (c.get("commit", {}).get("author") or {}).get("date")
        and datetime.fromisoformat(
            c["commit"]["author"]["date"].replace("Z", "+00:00")
        ).timestamp() >= week_ago
    )
    return {
        "total_fetched": len(commits),
        "commits_per_day": round(len(dates) / span_days, 2) if span_days else 0,
        "commits_last_7_days": recent_7d,
        "daily_counts": daily,
        "most_active_author": top_author,
        "most_recent_commit": dates and max(dates).isoformat(),
    }


@app.get("/")
def index():
    """Serve the single-page frontend."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/analyze")
async def analyze(url: str = Query(..., description="GitHub repository URL")):
    owner, repo = parse_github_url(url)
    key = f"{owner}/{repo}".lower()
    hit = cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL:
        return {**hit[1], "cached": True}

    base = f"{GITHUB_API}/repos/{owner}/{repo}"

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        # Fetch repo metadata, contributors, and commits concurrently.
        results = await asyncio.gather(
            fetch_json(client, base, f"{owner}/{repo}"),
            fetch_json(client, f"{base}/contributors?per_page=10", f"{owner}/{repo} contributors"),
            fetch_json(client, f"{base}/commits?per_page=30", f"{owner}/{repo} commits"),
            return_exceptions=False,
        )

    repo_data, remaining = results[0]
    contributors, _ = results[1]
    commits, _ = results[2]

    payload = {
        "cached": False,
        "repo": {
            "full_name": repo_data.get("full_name"),
            "description": repo_data.get("description"),
            "stars": repo_data.get("stargazers_count"),
            "forks": repo_data.get("forks_count"),
            "open_issues": repo_data.get("open_issues_count"),
            "language": repo_data.get("language"),
            "updated_at": repo_data.get("updated_at"),
            "url": repo_data.get("html_url"),
        },
        "contributors": [
            {
                "username": c.get("login"),
                "avatar_url": c.get("avatar_url"),
                "contributions": c.get("contributions"),
            }
            for c in contributors[:10]
        ],
        "commits": commit_metrics(commits),
        "recent_commits": [
            {"sha": (c.get("sha") or "")[:7],
             "message": ((c.get("commit", {}).get("message") or "").split("\n")[0])[:80],
             "author": (c.get("commit", {}).get("author") or {}).get("name"),
             "date": (c.get("commit", {}).get("author") or {}).get("date")}
            for c in commits[:10]
        ],
        "rate_limit_remaining": remaining,
    }
    cache[key] = (time.time(), payload)
    return payload
