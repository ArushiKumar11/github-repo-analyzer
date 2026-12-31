# My Prompts and Workflow

**Arushi Kumar** · AI Support Engineer assignment · [GitHub Repo Analyzer](https://github.com/ArushiKumar11/github-repo-analyzer)

[1. Prompts](#1-prompts) · [2. Workflow and debugging](#2-workflow-and-debugging)

## 1. Prompts

Expand a prompt to read it. The first six come from my initial build. The follow-ups combine saved Devin messages with prompt drafts from my planning chat. Formatting and links have been cleaned up. Earlier instructions reflect decisions at the time, some of which changed during testing.

### Day 1 · Initial build

<details>
<summary><strong>01 · Plan the project and set coding rules</strong></summary>

```text
Create a concise PLAN.md and .windsurfrules for a clean, minimal GitHub Repo Analyzer
web app.

Tech stack:
- Backend: Python 3.11 + FastAPI + httpx
- Frontend: Single-page vanilla HTML/CSS/JS served from static/index.html (no npm/node
  build step)
- Deployment: Single-container Dockerfile running on port 8000

Core requirements to cover in PLAN.md:
1. Input field accepting a public GitHub repo URL (parse owner/repo cleanly, support
trailing slashes or .git).
2. Fetch and display repo metadata (name, description, stars, forks, open issues,
primary language, last updated).
3. Fetch and display top contributors (username, avatar, contributions) and recent
commit activity + commit frequency metrics.
4. Graceful error handling for invalid URLs, 404/private repos, timeouts, and GitHub API
rate limits (HTTP 403/429 and X-RateLimit-Remaining headers), plus optional GITHUB_TOKEN
env var support.
5. Keep the codebase small (3-4 files max) and easy to walk through in under 3 minutes.

Only create PLAN.md and .windsurfrules first—do not write application code yet.
```

</details>

<details>
<summary><strong>02 · Build the FastAPI backend</strong></summary>

```text
Follow PLAN.md and .windsurfrules to build ONLY the backend files: requirements.txt and
main.py.

Requirements for requirements.txt:
- fastapi
- uvicorn
- httpx

Requirements for main.py:
1. Serve static/index.html at GET / (create a placeholder static/index.html if needed so
the app runs).
2. Expose GET /api/analyze?url=<repo_url> that parses owner and repo from URLs like
https://github.com/owner/repo (handling trailing slashes, .git suffix, and subpaths) and
returns HTTP 400 on invalid URLs.
3. Fetch data concurrently with httpx.AsyncClient from GitHub REST API:
- https://api.github.com/repos/{owner}/{repo}
- https://api.github.com/repos/{owner}/{repo}/contributors?per_page=10
- https://api.github.com/repos/{owner}/{repo}/commits?per_page=30
Include optional Authorization: Bearer <GITHUB_TOKEN> header if GITHUB_TOKEN env var is
set, plus a User-Agent header.
4. Compute simple commit frequency metrics from the last 30 commits (commits per day
over the span, most active author in recent commits, and daily commit counts).
5. Handle errors cleanly with clear JSON messages:
- 404: Repo not found or private
- 403 / 429 (or X-RateLimit-Remaining == "0"): GitHub API rate limit exceeded, including
  reset timestamp if available
- Network/timeout errors: 502 with readable message
- Also return remaining rate limit (X-RateLimit-Remaining) in the JSON response.

Keep main.py clean, well-commented, and under 180 lines. Do not build the full frontend
yet.
```

</details>

<details>
<summary><strong>03 · Connect the dashboard to the API</strong></summary>

```text
Follow PLAN.md and .windsurfrules to build the complete single-page frontend in
static/index.html (using vanilla HTML, CSS, and JS—no external frameworks or build
tools).

Inspect main.py first so every field name in the JS matches the exact JSON response from
GET /api/analyze?url=<repo_url>.

UI Requirements:

1. Clean, modern dark/light dashboard layout with a centered header ("GitHub Repo
Analyzer"), URL input box, "Analyze" button, and 2-3 clickable sample repo pills (e.g.,
https://github.com/psf/requests, https://github.com/fastapi/fastapi) for fast testing.

2. Loading spinner state while fetching and a clear, styled error alert banner
displaying backend error messages (e.g., invalid URL, 404 repo not found, or GitHub rate
limit exceeded).

3. Repository Metadata section: repo full name (linked to GitHub), description, stars,
forks, open issues, primary language, and last updated timestamp.

4. Commit Activity & Metrics section: commits per day, commits in last 7 days, most
active recent author, a simple CSS bar chart showing daily commit counts, and a clean
list of recent commits (message, author, date).

5. Top Contributors section: grid/list with avatar image, username link, and
contribution count.

6. Footer showing the remaining GitHub API rate limit returned by the backend.

Keep static/index.html self-contained, readable, and easy to walk through in a demo.
```

</details>

<details>
<summary><strong>04 · Package the application and document setup</strong></summary>

```text
Now complete the final step: Dockerize the entire project and add a concise README.md.

Requirements:
1. Create a lightweight Dockerfile using python:3.11-slim:
- Set WORKDIR /app
- Copy requirements.txt and run pip install --no-cache-dir -r requirements.txt
- Copy main.py and static/
- Expose port 8000 and run uvicorn main:app --host 0.0.0.0 --port 8000
2. Create a .dockerignore file (excluding __pycache__, .git, .venv, *.pyc).
3. Create a short, crisp README.md with:
- Project overview & features
- How to run with Docker (docker build & docker run commands, including optional -e
  GITHUB_TOKEN=...)
- How to run locally
4. Build the Docker image (docker build -t github-repo-analyzer .) and run a quick
container test to confirm http://localhost:8000 responds with HTTP 200. (Make sure
Docker Desktop is running; if Docker daemon isn't started yet, let me know.)
```

</details>

<details>
<summary><strong>05 · Initialize the repository</strong></summary>

```text
initialise with git, push it to https://github.com/ArushiKumar11/github-repo-analyzer
```

</details>

<details>
<summary><strong>06 · Request manual test cases</strong></summary>

```text
pushed - generate a few test cases now - i will check on the localhost website
```

</details>

### Day 2 · Review and corrections

<details>
<summary><strong>07 · Review the first draft before editing</strong></summary>

```text
I have built this GitHub Repo Analyzer as part of an AI Support Engineer assignment for
Cognition.

Before making any changes, thoroughly review my existing codebase, including main.py,
static/index.html, Dockerfile, requirements.txt, README.md, PLAN.md and .windsurfrules.

The assignment's core requirements are:
- Accept a public GitHub repository URL through a GUI.
- Fetch and display repository metadata.
- Display contributor and commit activity.
- Handle rate limiting and failed API calls gracefully.
- Run the entire application through Docker.
- Keep the architecture simple enough to explain in a seven-minute technical
  walkthrough.

Review the project from three perspectives:
1. A senior software engineer reviewing code quality.
2. A support engineer investigating potential user problems.
3. A first-time user interacting with the application.

Specifically investigate:
- Accuracy of commit frequency and activity metrics.
- GitHub API pagination and rate-limit handling.
- Empty, private, renamed and nonexistent repositories.
- URL validation and security.
- Caching behavior and potential stale data.
- Error messages and recovery experience.
- Frontend usability and accessibility.
- Docker configuration and reproducibility.
- Missing tests and documentation.
- Opportunities for a meaningful AI-powered feature.

For every finding, provide:
- Priority: Critical, High, Medium or Low.
- Relevant file and line number.
- What is wrong.
- A realistic scenario where it would happen.
- Impact on the user.
- The simplest recommended solution.

Separate confirmed bugs from optional enhancements.

Preserve the existing FastAPI and vanilla JavaScript architecture.
Avoid unnecessary dependencies, frameworks and overengineering.

DO NOT modify any files yet.
DO NOT implement any fixes yet.

Give me a prioritized review report and a recommended implementation plan. Wait for my
approval before making changes.
```

</details>

<details>
<summary><strong>08 · Correct API handling and protect repository data</strong></summary>

```text
Let's proceed with Phase 1 only.

Implement B1, B2, B3, B4 and B6 from your review.

Additionally, address the following scenarios:

1. Empty repositories:
- Handle GitHub's empty repository responses gracefully.
- Display available repository metadata with an appropriate "No commits yet" message
  instead of failing the entire analysis.

2. Rate limiting and permissions:
- Differentiate genuine GitHub rate limits from other 403 permission errors using
  response headers and GitHub's response.
- Do not reject successful responses with zero remaining requests.
- Provide actionable, user-friendly error messages.

3. Public repository enforcement:
- Ensure that even when GITHUB_TOKEN is configured, private or internal repository
  information is never returned or cached.

4. URL validation:
- Preserve support for valid GitHub URLs, trailing slashes, .git suffixes and repository
  subpaths.
- Correctly distinguish reserved GitHub routes from valid repository names.

5. Frontend safety:
- Safely render all externally sourced GitHub data.
- Prefer textContent where practical and validate external links before rendering them.

Keep the implementation minimal and readable.
Preserve the existing architecture, styling and functionality.
Avoid unnecessary abstractions or new dependencies.

Do not implement Phase 2, 3 or 4 yet.
Do not commit or push any changes.

After implementation:
- Run focused verification checks for each fix.
- Show me the before-and-after behavior.
- Explain the root cause of each bug in simple language.
- Summarize which files changed and why.
- Report any remaining limitations or unverified scenarios.

Wait for my review before proceeding further.
```

</details>

<details>
<summary><strong>09 · Distinguish failed requests from empty results</strong></summary>

```text
I've reviewed your Phase 1 implementation report.

One concern before proceeding: returning an empty list for every
failed commits or contributors request could mislead users into
thinking a repository has no activity when the API actually failed.

Please address this distinction while implementing Phase 2
(B5, B7, B8, B9 and B10).

1. Partial API failures
- Differentiate genuinely empty repositories from failed API requests.
- Preserve successfully fetched repository information.
- Display contextual warnings for unavailable sections.
- Never present unavailable data as zero or as confirmed inactivity.
- Avoid caching incomplete results as successful analyses.
- Ensure Markdown exports also distinguish missing data.

2. Commit analytics accuracy
- Review the existing 30-commit sampling limitation.
- Ensure metrics clearly communicate their scope.
- If only 30 commits are fetched, do not present them as
complete repository-wide statistics.
- Calculate average commits per day using an inclusive date range.
- Handle single-day activity and empty repositories correctly.
- Fill missing dates with zero counts within a sensible bounded
chart window. Avoid creating excessively large charts for
repositories with sparse commit histories.
- Keep API calls efficient and avoid unnecessary pagination.

3. Improve metric labels
- Rename Open Issues to Open Issues & PRs.
- Clearly label the commit sample size and analysis window.
- Add concise tooltips where a metric may be misunderstood.

4. Cache transparency
- Show whether results are cached or freshly fetched.
- Display when the data was last fetched.
- Avoid presenting stale API quota information as current.
- Keep the cache duration at five minutes.

5. User experience
- Implement B8 and B9 from your original review.
- Ensure loading, success, partial success, empty and error
states are visually distinct.
- Keep the existing design and dark/light theme.
- Preserve Markdown export functionality and ensure it reflects
the corrected metrics.

Before making changes, briefly explain your intended approach
for commit analytics and partial API failures, then proceed
with implementation.

Keep the code simple, maintainable and easy to explain.
Do not introduce new frameworks or unnecessary dependencies.

Do not implement automated test files, AI features or a major
UI redesign yet.

Do not commit or push.

After implementation, verify the changes using focused checks,
including simulated partial API failures.

Summarize:
- What changed and why.
- How the metrics are now calculated.
- How partial failures are represented.
- Example before-and-after outputs.
- Remaining limitations and unverified scenarios.

Wait for my review before continuing.
```

</details>

### Day 2 · Docker and metric checks

<details>
<summary><strong>10 · Check the background server</strong></summary>

```text
Please check the status of the background command.

If it is a long-running development server, leave it running
in the background and continue with the remaining implementation
and verification steps.

If it is stalled, identify the cause and resolve it without
discarding existing changes.

Do not start any additional phases yet.
```

</details>

<details>
<summary><strong>11 · Verify the Docker build end to end</strong></summary>

```text
Let's rebuild the Docker application and perform end-to-end
verification of Phase 1 and Phase 2.

1. Docker rebuild
- Inspect the existing Docker container and image.
- Build a fresh image using the latest code.
- Replace only the existing github-repo-analyzer container.
- Run the updated application on localhost:8000.
- Preserve existing environment configuration without exposing
any tokens or secrets.
- Confirm that the container is healthy and serving the latest
application.

2. Verify the following scenarios through the Docker application:

- https://github.com/psf/requests
Normal repository analysis.

- https://github.com/facebook/react
High-activity repository and sample-capped metrics.

- https://github.com/requests/requests
Renamed repository and redirect handling.

- https://github.com/ArushiKumar11/github-repo-analyzer
Small repository analysis.

- An invalid URL.
- A nonexistent repository.
- Repeated analysis of the same repository to verify caching.

3. Review two potential edge cases:
- Ensure last_7_days_capped is only true when the fetched
sample reaches the 30-commit limit and all sampled commits
fall within the last seven days. A repository with only four
commits should display 4, not 4+.
- Ensure inclusive span_days uses UTC calendar dates rather
than elapsed 24-hour periods.

4. Frontend verification
If browser automation is available, verify:
- Loading states and successful rendering.
- Error messages and recovery.
- Dark and light themes.
- Contributor links and avatars.
- Commit chart and metric tooltips.
- Markdown export.
- Cached result indicator.
- Browser console errors.
- Basic mobile responsiveness.

Do not claim frontend verification if you cannot execute
the JavaScript in a browser.

5. Report
Provide a concise pass/fail table with actual results.
Include the Docker commands used so I can reproduce them
during my interview.

Keep the updated Docker container running on port 8000.
Once Docker is verified, stop only the temporary project
development server on port 8001.

Do not implement new features, redesign the UI, commit or push.
Report any issues discovered before making further code changes.
```

</details>

<details>
<summary><strong>12 · Verify the sample limit and UTC day boundaries</strong></summary>

```text
Good catch. Proceed with fixing both confirmed edge cases before rebuilding Docker.

1. Only set last_7_days_capped when the sample reaches the 30-commit limit and all
sampled commits fall within the last seven days.

2. Calculate inclusive span_days using UTC calendar dates rather than elapsed 24-hour
periods.

Verify both fixes with deterministic test cases, including:
- 4 recent commits → 4, not 4+
- 30 recent commits → 30+
- 30 commits spanning more than seven days → uncapped
- Two commits across UTC midnight → 2 calendar days
- Multiple commits on the same UTC date → 1 day
- Empty repository → no calculation errors

After these fixes, continue with the complete Docker rebuild and end-to-end verification
from my previous instructions.

Do not introduce additional features or unrelated changes.

Provide the final verification report, including actual test results and any remaining
limitations or unverified scenarios.

Do not commit or push.
```

</details>

### Day 2 · Desktop polish, testing and handoff

<details>
<summary><strong>13 · Polish the desktop experience</strong></summary>

```text
Let's finish the project efficiently. Keep responses concise to conserve context.

Make these targeted improvements in static/index.html:

1. Replace the broken httpx/httpx sample with encode/httpx.

2. Improve the landing page:
- Add a subtitle below the heading:
  "Explore repository activity, contributors, and development trends for any public
GitHub repository."
- Improve spacing and visual hierarchy.
- Change "Try:" to "Try an example:"
- Preserve the existing GitHub-inspired aesthetic.

3. Improve the commit chart:
- Fix overlapping date labels and bars.
- Keep all 14 bars visible with readable dates.
- Preserve hover tooltips.
- Ensure zero-count days do not appear as positive activity.
- Clarify that the chart represents sampled commits.

4. Improve usability:
- Make recent commit SHAs clickable GitHub links.
- Add an accessible search input label.
- Provide a manual-copy fallback when clipboard access fails.

Preserve existing functionality, dark/light themes, security protections and backend
logic.

Desktop only. Do not spend time on mobile responsiveness, mobile testing or responsive
redesign.

No new dependencies, unrelated features or major redesign.
Do not commit or push.

Verify desktop functionality and keep your response under 100 words.
```

</details>

<details>
<summary><strong>14 · Add repository insights and regression tests</strong></summary>

```text
Implement two final improvements: Repository Insights and automated regression tests.

1. Repository Insights

Add a compact "Repository Insights" section below repository metadata and above Commit
Activity.

Generate up to three concise, human-readable observations using existing data:
- Recency: how recently the latest sampled commit was authored.
- Activity: summarize commits within the last seven days, respecting sample limits and
  capped counts.
- Contributor concentration: calculate the top contributor's percentage of contributions
  among the displayed contributors, explicitly stating the scope.

Use deterministic logic. No external AI APIs or dependencies.
Do not label this as AI-generated.

Avoid unsupported judgments about repository health or quality.
Handle missing, empty and partial data gracefully.
Keep the section visually subtle and consistent with both themes.
Include insights in the Markdown export.

2. Automated regression tests

Create test_main.py using Python unittest and unittest.mock.

Cover:
- Valid and invalid GitHub URLs.
- Empty commit history.
- Inclusive UTC calendar-day calculations.
- Four recent commits versus 30 capped recent commits.
- Rate limiting versus permission errors.
- Successful response with zero remaining quota.
- Private repository rejection.
- Partial API failures and cache behavior.

Mock external API calls. Tests must run offline.
Run python -m unittest -v and report actual results.

3. Clipboard fallback

If both clipboard methods fail, display a selectable read-only textarea containing the
Markdown so users can copy it manually.

Keep everything concise and easy to explain.
No new dependencies, mobile work or unrelated changes.
Do not commit or push.
Do not rebuild Docker yet.

Keep your response under 150 words.
```

</details>

<details>
<summary><strong>15 · Document the final build and verify it in Docker</strong></summary>

```text
We are preparing the final submission. No additional features.
Keep responses concise to conserve context.

1. README.md

Rewrite the README to be professional, concise and suitable for a technical hiring
reviewer.

Include:
- Project overview and problem statement.
- Features, including Repository Insights and Markdown export.
- Technology stack and rationale.
- Simple architecture and request flow diagram.
- Docker build and run commands as the primary setup method.
- Optional local development instructions.
- Optional GITHUB_TOKEN configuration without exposing credentials.
- API endpoint and example usage.
- Instructions for running the 13 automated tests.
- Design decisions: async requests, caching, deterministic insights and lightweight
  frontend.
- Known limitations: 30-commit sample, five-minute cache, GitHub rate limits and partial
  API failures.
- Brief, factual description of the Windsurf/Devin IDE assisted development workflow.

Avoid exaggerated claims, excessive emojis and unnecessary documentation. Do not label
deterministic insights as AI-generated.

2. Project cleanup

- Review requirements.txt and pin currently working versions if not already pinned.
- Check .gitignore and .dockerignore.
- Check for secrets, temporary files and debugging artifacts.
- Ensure PLAN.md distinguishes original plans from implemented functionality.
- Preserve .windsurfrules and development history.

3. Final verification

- Run all 13 automated tests.
- Rebuild the Docker image with the latest changes.
- Replace only this project's existing container on port 8000.
- Verify the application in a desktop browser.
- Specifically verify:
  - Repository Insights and calculation accuracy.
  - Markdown export and manual-copy fallback.
  - Clickable commit links.
  - Chart labels and zero-count days.
  - Error handling and recovery.
  - Dark and light themes.
  - Cached results.
- Check browser errors where possible.
- Minimize live GitHub API calls.
- Clearly distinguish verified and unverified functionality.

4. Final report

Provide:
- Automated test results.
- Docker container status.
- Browser verification results.
- List of changed files.
- Exact Docker commands needed for my live demonstration.
- Remaining limitations or submission blockers.

Keep the latest container running on localhost:8000.

No new features, mobile work, external AI integrations, architecture changes or
unnecessary dependencies.

Do not commit or push. I handle Git manually.

Keep your final response under 200 words.
```

</details>

## 2. Workflow and debugging

### How I built the analyzer

I started with a question a developer might ask before contributing to a project. How recently has the repository changed, and who is contributing? I asked Devin Desktop (formerly Windsurf) to write the plan and project rules first. I then split the work into backend, frontend and Docker tasks. Having Devin read the backend response before building the dashboard helped keep the field names consistent.

When someone submits a URL, FastAPI validates it and checks the five-minute cache. On a cache miss, `httpx.AsyncClient` fetches metadata, contributors and recent commits concurrently. The dashboard turns those results into a chart, a short summary and a Markdown export. I kept the insights rule-based so a reader can trace each claim to the displayed data. For example, the contributor percentage uses only the contributors shown.

### What changed after review

The most important correction came from asking what a user would conclude if just one GitHub request failed. Devin’s first fix returned an empty list when the commits request failed. That could tell someone an active repository had no commits. I asked Devin to preserve the metadata, mark unavailable sections with a warning and skip caching incomplete results. The Markdown export carries the warning too.

| What went wrong | How we addressed it |
| --- | --- |
| A renamed repository returned a redirect that the app tried to parse as JSON. | Enabled redirect handling and checked that `requests/requests` resolved to `psf/requests`. |
| A successful request using the last available API call was discarded. | Kept successful responses and checked error headers to distinguish throttling from permission failures. |
| A four-commit repository could display `4+`. | Required a full 30-commit sample before adding the lower-bound marker. |
| Two commits across midnight could count as one day. | Used inclusive UTC calendar dates. Two commits at 23:00 and 01:00 on consecutive dates span two days. |
| The preview browser blocked clipboard access. | Added a selectable text box so the user can still copy the Markdown. |

### How I checked the result

I kept Git commits and pushes in my terminal and asked Devin to report what it could verify. Devin reported **13 passing offline tests** using `unittest.mock`, followed by a Docker rebuild and desktop Chromium checks on port 8000. These included repeating a search to check the cache, recovering from an invalid URL and copying the summary when clipboard access was blocked.

The main trade-off is coverage. A single request retrieves up to 30 commits, which limits API usage. The dashboard labels the sample and shows a 14-day chart ending at the latest sampled commit. A busy repository may have more activity than that sample captures.

[Back to prompts](#1-prompts)
