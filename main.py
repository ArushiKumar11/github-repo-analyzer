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
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

app = FastAPI(title="GitHub Repo Analyzer")

GITHUB_API = "https://api.github.com"
TIMEOUT = 10.0
CACHE_TTL = 300  # seconds
cache: dict[str, tuple[float, dict]] = {}
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

# Matches github.com/owner/repo and git@github.com:owner/repo, tolerating
# scheme, www, trailing slashes, .git suffix, and extra subpaths (e.g. /tree/main).
URL_RE = re.compile(
    r"^(?:git@github\.com:|(?:https?://)?(?:www\.)?github\.com/)([^/?#\s]+)/([^/?#\s]+)",
    re.IGNORECASE,
)

# First path segments GitHub reserves — never valid owner names.
RESERVED_OWNERS = {
    "about", "apps", "collections", "contact", "customer-stories", "enterprise",
    "events", "explore", "features", "login", "logout", "marketplace", "new",
    "nonprofit", "notifications", "orgs", "organizations", "pricing", "readme",
    "search", "security", "settings", "signup", "site", "sponsors", "topics",
    "trending",
}


def parse_github_url(url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub URL. Raises HTTPException(400) on failure."""
    match = URL_RE.match(url.strip())
    if not match:
        raise HTTPException(400, "Invalid GitHub repository URL")
    owner, repo = match.group(1), match.group(2)
    repo = repo.removesuffix(".git").rstrip("/")
    if not owner or not repo or owner.lower() in RESERVED_OWNERS:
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


def rate_limit_reset(resp: httpx.Response) -> str:
    """Best-effort reset time from rate-limit response headers."""
    reset = resp.headers.get("X-RateLimit-Reset")
    if reset and reset.isdigit():
        return datetime.fromtimestamp(int(reset), tz=timezone.utc).isoformat()
    retry = resp.headers.get("Retry-After")
    if retry and retry.isdigit():
        return datetime.fromtimestamp(time.time() + int(retry), tz=timezone.utc).isoformat()
    return "unknown"


def handle_github_response(resp: httpx.Response, endpoint: str) -> None:
    """Map GitHub API error responses to clean HTTPExceptions."""
    if resp.status_code == 404:
        raise HTTPException(404, f"Repository not found or private: {endpoint}")
    if resp.status_code == 429:
        raise HTTPException(
            429,
            f"GitHub API rate limit exceeded (resets at {rate_limit_reset(resp)}). "
            "Try again later or set GITHUB_TOKEN.",
        )
    if resp.status_code == 403:
        # 403 is ambiguous: primary rate limit, secondary/abuse limit, or a
        # genuine permission error. Headers tell them apart.
        remaining = resp.headers.get("X-RateLimit-Remaining")
        if remaining == "0" or resp.headers.get("Retry-After"):
            raise HTTPException(
                429,
                f"GitHub API rate limit exceeded (resets at {rate_limit_reset(resp)}). "
                "Try again later or set GITHUB_TOKEN.",
            )
        raise HTTPException(
            403,
            f"GitHub denied access to {endpoint} — the repository may be private, "
            "blocked, or restricted.",
        )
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
    """Derive activity stats from a bounded sample of recent commits.

    All figures describe the fetched sample only — never repo-wide totals.
    """
    dates = []
    author_counts: dict[str, int] = {}
    for c in commits:
        commit = c.get("commit", {})
        author_date = (commit.get("author") or {}).get("date")
        if author_date:
            dates.append(datetime.fromisoformat(author_date.replace("Z", "+00:00")))
        name = (commit.get("author") or {}).get("name") or "unknown"
        author_counts[name] = author_counts.get(name, 0) + 1

    empty = {
        "sample_size": len(commits), "window_start": None, "window_end": None,
        "span_days": 0, "commits_per_day": 0, "commits_last_7_days": 0,
        "last_7_days_capped": False, "daily_counts": {},
        "most_active_author": None, "most_recent_commit": None,
    }
    if not dates:
        return empty

    oldest, newest = min(dates), max(dates)
    # Calendar-day span in UTC, inclusive — not elapsed 24-hour periods.
    span_days = (newest.date() - oldest.date()).days + 1

    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    last_7 = [d for d in dates if d >= week_ago]
    # Only a lower bound when the sample hit the fetch limit AND doesn't
    # reach back 7 days; a smaller sample is the repo's complete history.
    capped = len(commits) >= 30 and oldest > week_ago

    # Zero-filled daily counts for a bounded 14-day window ending at the
    # newest commit, so the chart is continuous without huge sparse ranges.
    chart_end = newest.date()
    daily: dict[str, int] = {}
    d = chart_end - timedelta(days=13)
    while d <= chart_end:
        daily[d.isoformat()] = 0
        d += timedelta(days=1)
    for dt in dates:
        key = dt.date().isoformat()
        if key in daily:
            daily[key] += 1

    return {
        "sample_size": len(commits),
        "window_start": oldest.isoformat(),
        "window_end": newest.isoformat(),
        "span_days": span_days,
        "commits_per_day": round(len(dates) / span_days, 2),
        "commits_last_7_days": len(last_7),
        "last_7_days_capped": capped,
        "daily_counts": daily,
        "most_active_author": max(author_counts, key=author_counts.get),
        "most_recent_commit": newest.isoformat(),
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
        # Don't present the original fetch's quota as current.
        return {**hit[1], "cached": True, "rate_limit_remaining": None}

    base = f"{GITHUB_API}/repos/{owner}/{repo}"

    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True) as client:
        # Fetch repo metadata, contributors, and commits concurrently.
        # return_exceptions=True so a failure in the secondary calls can be
        # degraded gracefully instead of failing the whole analysis.
        results = await asyncio.gather(
            fetch_json(client, base, f"{owner}/{repo}"),
            fetch_json(client, f"{base}/contributors?per_page=10", f"{owner}/{repo} contributors"),
            fetch_json(client, f"{base}/commits?per_page=30", f"{owner}/{repo} commits"),
            return_exceptions=True,
        )

    repo_res, contrib_res, commits_res = results

    # The repo metadata call is required — surface its errors (400/403/404/429/5xx).
    if isinstance(repo_res, HTTPException):
        raise repo_res
    if isinstance(repo_res, Exception):
        raise HTTPException(502, "Unexpected response from GitHub API")
    repo_data, remaining = repo_res

    # Never expose private/internal repos, even with a privileged GITHUB_TOKEN.
    if repo_data.get("private") or repo_data.get("visibility") in {"private", "internal"}:
        raise HTTPException(404, "Repository not found or private")

    # Contributors/commits are best-effort but must stay distinguishable:
    # None means "the API call failed" (show a warning), while an empty list
    # means the repo genuinely has no data (e.g. an empty repository).
    contributors = contrib_res[0] if isinstance(contrib_res, tuple) else None
    commits = commits_res[0] if isinstance(commits_res, tuple) else None
    if contributors is not None and not isinstance(contributors, list):
        contributors = None
    if commits is not None and not isinstance(commits, list):
        commits = None

    warnings = []
    if contributors is None:
        detail = getattr(contrib_res, "status_code", "error")
        warnings.append(f"Contributor data unavailable (GitHub API {detail}).")
    if commits is None:
        detail = getattr(commits_res, "status_code", "error")
        warnings.append(f"Commit activity unavailable (GitHub API {detail}).")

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
        ] if contributors is not None else None,
        "commits": commit_metrics(commits) if commits is not None else None,
        "recent_commits": [
            {"sha": (c.get("sha") or "")[:7],
             "message": ((c.get("commit", {}).get("message") or "").split("\n")[0])[:80],
             "author": (c.get("commit", {}).get("author") or {}).get("name"),
             "date": (c.get("commit", {}).get("author") or {}).get("date")}
            for c in commits[:10]
        ] if commits is not None else None,
        "warnings": warnings,
        "data_as_of": datetime.now(timezone.utc).isoformat(),
        "rate_limit_remaining": remaining,
    }
    # Don't cache incomplete results as successful analyses.
    if not warnings:
        # Evict expired entries so the in-memory cache can't grow unboundedly.
        now = time.time()
        for k in [k for k, (ts, _) in cache.items() if now - ts >= CACHE_TTL]:
            del cache[k]
        cache[key] = (now, payload)
    return payload
