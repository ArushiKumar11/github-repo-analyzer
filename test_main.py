"""Offline regression tests for the GitHub Repo Analyzer backend.

Run: python -m unittest -v
"""

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
from fastapi import HTTPException

import main

REPO = {
    "full_name": "o/r", "private": False, "visibility": "public",
    "description": "d", "stargazers_count": 1, "forks_count": 0,
    "open_issues_count": 0, "language": "Python",
    "updated_at": "2026-01-01T00:00:00Z", "html_url": "https://github.com/o/r",
}


def commit(days_ago: float, name: str = "A") -> dict:
    ts = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
    return {"commit": {"author": {"name": name, "date": ts}}}


def commit_at(iso: str, name: str = "A") -> dict:
    return {"commit": {"author": {"name": name, "date": iso}}}


def fake_fetch_json(repo_json=None, contributors=None, commits=None, fail=()):
    """Return an async fetch_json stand-in keyed on the request URL."""
    repo_json = REPO if repo_json is None else repo_json

    async def _f(client, url, endpoint):
        if "contributors" in url:
            if "contributors" in fail:
                raise HTTPException(502, "simulated contributors failure")
            return (contributors or [], "50")
        if "commits" in url:
            if "commits" in fail:
                raise HTTPException(502, "simulated commits failure")
            return (commits or [], "50")
        return (repo_json, "50")

    return _f


def gh_response(code: int, headers: dict | None = None) -> httpx.Response:
    return httpx.Response(
        code, headers=headers or {},
        request=httpx.Request("GET", "https://api.github.com/x"),
    )


class TestUrlParsing(unittest.TestCase):
    def test_valid_urls(self):
        for u, exp in [
            ("https://github.com/psf/requests", ("psf", "requests")),
            ("github.com/psf/requests/", ("psf", "requests")),
            ("https://github.com/psf/requests.git", ("psf", "requests")),
            ("https://github.com/psf/requests/tree/main", ("psf", "requests")),
            ("git@github.com:psf/requests.git", ("psf", "requests")),
            ("HTTPS://GITHUB.COM/PSF/REQUESTS", ("PSF", "REQUESTS")),
        ]:
            with self.subTest(url=u):
                self.assertEqual(main.parse_github_url(u), exp)

    def test_repo_named_like_reserved_word_is_valid(self):
        self.assertEqual(main.parse_github_url("https://github.com/owner/features"),
                         ("owner", "features"))

    def test_invalid_urls(self):
        for u in [
            "not a url", "https://gitlab.com/a/b", "https://github.com/owner",
            "https://github.com:443/owner/repo",
            "https://github.com/login/oauth",      # reserved route
            "https://github.com/explore/trending",  # reserved route
        ]:
            with self.subTest(url=u):
                with self.assertRaises(HTTPException) as ctx:
                    main.parse_github_url(u)
                self.assertEqual(ctx.exception.status_code, 400)


class TestCommitMetrics(unittest.TestCase):
    def test_empty_history(self):
        m = main.commit_metrics([])
        self.assertEqual(m["sample_size"], 0)
        self.assertEqual(m["commits_per_day"], 0)
        self.assertEqual(m["daily_counts"], {})
        self.assertIsNone(m["most_recent_commit"])

    def test_inclusive_utc_calendar_span(self):
        commits = [
            commit_at("2026-12-30T23:59:00Z"),
            commit_at("2026-12-31T00:01:00Z"),
        ]
        self.assertEqual(main.commit_metrics(commits)["span_days"], 2)
        same_day = [commit_at("2026-12-30T01:00:00Z"),
                    commit_at("2026-12-30T12:00:00Z"),
                    commit_at("2026-12-30T23:00:00Z")]
        self.assertEqual(main.commit_metrics(same_day)["span_days"], 1)

    def test_capped_only_at_fetch_limit(self):
        # 4 recent commits -> exact count, never capped
        m = main.commit_metrics([commit(0), commit(1), commit(2), commit(3)])
        self.assertEqual(m["commits_last_7_days"], 4)
        self.assertFalse(m["last_7_days_capped"])
        # 30 commits all within 7 days -> lower bound
        m = main.commit_metrics([commit(0) for _ in range(30)])
        self.assertEqual(m["commits_last_7_days"], 30)
        self.assertTrue(m["last_7_days_capped"])
        # 30 commits spanning >7 days -> sample reaches back, uncapped
        m = main.commit_metrics([commit(0), commit(1)] + [commit(10) for _ in range(28)])
        self.assertFalse(m["last_7_days_capped"])
        self.assertEqual(m["commits_last_7_days"], 2)


class TestErrorMapping(unittest.TestCase):
    def test_success_with_zero_remaining_does_not_raise(self):
        main.handle_github_response(gh_response(200, {"X-RateLimit-Remaining": "0"}), "o/r")

    def test_rate_limit_403_vs_permission_403(self):
        with self.assertRaises(HTTPException) as ctx:
            main.handle_github_response(
                gh_response(403, {"X-RateLimit-Remaining": "0",
                                  "X-RateLimit-Reset": "1767225600"}), "o/r")
        self.assertEqual(ctx.exception.status_code, 429)
        self.assertIn("GITHUB_TOKEN", ctx.exception.detail)
        with self.assertRaises(HTTPException) as ctx:
            main.handle_github_response(
                gh_response(403, {"Retry-After": "60"}), "o/r")
        self.assertEqual(ctx.exception.status_code, 429)
        with self.assertRaises(HTTPException) as ctx:
            main.handle_github_response(
                gh_response(403, {"X-RateLimit-Remaining": "59"}), "o/r")
        self.assertEqual(ctx.exception.status_code, 403)

    def test_404_and_5xx(self):
        with self.assertRaises(HTTPException) as ctx:
            main.handle_github_response(gh_response(404), "o/r")
        self.assertEqual(ctx.exception.status_code, 404)
        with self.assertRaises(HTTPException) as ctx:
            main.handle_github_response(gh_response(500), "o/r")
        self.assertEqual(ctx.exception.status_code, 502)


class TestAnalyze(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        main.cache.clear()

    async def test_private_repo_rejected_and_not_cached(self):
        private = dict(REPO, private=True, visibility="private")
        with patch.object(main, "fetch_json", new=fake_fetch_json(repo_json=private)):
            with self.assertRaises(HTTPException) as ctx:
                await main.analyze(url="https://github.com/o/priv")
        self.assertEqual(ctx.exception.status_code, 404)
        self.assertNotIn("o/priv", main.cache)

    async def test_partial_failure_warns_and_skips_cache(self):
        contribs = [{"login": "a", "avatar_url": "https://x", "contributions": 1}]
        with patch.object(main, "fetch_json",
                          new=fake_fetch_json(contributors=contribs, commits=[commit(0)],
                                              fail=("commits",))):
            p = await main.analyze(url="https://github.com/o/r")
        self.assertIsNone(p["commits"])
        self.assertIsNone(p["recent_commits"])
        self.assertEqual(len(p["contributors"]), 1)
        self.assertTrue(p["warnings"])
        self.assertNotIn("o/r", main.cache)

    async def test_empty_repo_is_success_not_failure(self):
        with patch.object(main, "fetch_json", new=fake_fetch_json(commits=[], contributors=[])):
            p = await main.analyze(url="https://github.com/o/empty")
        self.assertEqual(p["warnings"], [])
        self.assertEqual(p["commits"]["sample_size"], 0)
        self.assertEqual(p["contributors"], [])

    async def test_cache_hit_hides_stale_quota(self):
        commits = [commit(d) for d in (0, 1, 2)]
        contribs = [{"login": "a", "avatar_url": "https://x", "contributions": 1}]
        fake = fake_fetch_json(contributors=contribs, commits=commits)
        with patch.object(main, "fetch_json", new=fake):
            p1 = await main.analyze(url="https://github.com/o/r")
            p2 = await main.analyze(url="https://github.com/o/r")
        self.assertFalse(p1["cached"])
        self.assertTrue(p2["cached"])
        self.assertIsNone(p2["rate_limit_remaining"])
        self.assertEqual(p1["data_as_of"], p2["data_as_of"])


if __name__ == "__main__":
    unittest.main()
