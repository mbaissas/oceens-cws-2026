# The pipeline: what it does not see, and what it costs

The pipeline is in [`architecture.yml`](../.github/workflows/architecture.yml) and [`promote.yml`](../.github/workflows/promote.yml). The screenshots are in [`docs/evidence/`](evidence/README.md).

## 1. What each job looks at

| Job | When | What it checks |
|---|---|---|
| `architecture` | Every push and pull request | No private name used outside its package, no import cycle |
| `test` | Every push and pull request | What the Python code does, in 35 tests |
| `deploy to staging` | After a merge, if both jobs passed | The image starts, and `/dev/login` answers `200` from the new commit |
| `promote to production` | By hand | The same check, on production, with an image that staging already ran |

A green job only means that it found nothing where it looks.

## 2. What the pipeline does not see (C2.f)

### Seen too late: an app that cannot start

[PR #10](https://github.com/mbaissas/oceens-cws-2026/pull/10) changed the start command in the `Dockerfile` from `oceens` to `oceans`, on purpose. **Every check was green, so it could merge**: `architecture` and `test` never start the image.

The error only showed after the merge. `deploy to staging` went red ([run #25](https://github.com/mbaissas/oceens-cws-2026/actions/runs/52969386799)) and staging was down until the fix, [PR #11](https://github.com/mbaissas/oceens-cws-2026/pull/11). Production was not touched: the Promotion skipped run #25.

**The test that would have caught it** builds the image on the pull request, starts it, and waits for a `200`:

```bash
docker build -t candidate .
docker run -d --name candidate -e AUTH_MODE=dev -p 8000:8000 candidate
curl --fail --retry 30 --retry-delay 1 --retry-all-errors http://localhost:8000/dev/login
```

I tried the same idea on my computer, with the two images the pipeline had built:

| Image | Result |
|---|---|
| `99b4eae` (PR #10) | Does not start: `exec: "oceans": executable file not found in $PATH` |
| `1b9f885` (PR #11) | Answers `200` after a few seconds |

This job is not in the pipeline yet. To block a merge, it must also be added to the ruleset.

### Never seen: a dashboard that crashes

The dashboards show the time left because [`pages.py`](../src/oceens/routers/pages.py) gives `summaries` to the page. If someone deletes that line, a dashboard that lists a survey with answers fails with an error 500, and **every job stays green**:

- `architecture`: no import changed.
- `test`: the tests of the survey list fill the template themselves. No test opens a dashboard through its route.
- `deploy to staging`: it only opens `/dev/login`.

**The test that would catch it** signs in, opens a dashboard that lists a survey whose summaries are waiting, and checks for a `200` and the text "encore environ".

### Never seen: summaries that no longer get written

The daemon that writes the summaries is a separate process. If it stops, `/dev/login` still answers `200`. The test would ask for one summary on staging, with a fake LLM, and check that it gets done.

## 3. What a push costs on a private repository (C2.g)

This repository is public, so its runs are free. On a private one, GitHub counts minutes and [rounds each job up to a whole minute](https://docs.github.com/en/billing/reference/actions-runner-pricing). A Linux minute costs $0.006.

Real durations of the last change, PR #11:

| Step | Jobs | Real time | Counted |
|---|---|---|---|
| One push to the pull request (runs #26 and #27) | 10 s + 15 s + 12 s + 12 s | 49 s | **4 min** |
| The merge (run #28) | 12 s + 15 s + 150 s | 2 min 57 s | **5 min** |
| The Promotion (run #3) | 3 s + 65 s | 1 min 8 s | **3 min** |
| **Total** | 9 jobs | 4 min 54 s | **12 min, $0.07** |

- **A push to a pull request costs 4 min for 49 s of work.** The workflow runs twice, once for `push` and once for `pull_request`, and each of the 4 jobs is rounded up.
- **A broken deploy costs more than a whole good change**: run #25 counts 16 min, because the job waits up to 700 s for an answer.
- GitHub Free [includes $12 a month](https://docs.github.com/en/billing/concepts/product-billing/github-actions) for private repositories: 2,000 min, or about 166 changes like this one.

## 4. How to reduce it

| Change | Saves | What we lose |
|---|---|---|
| **1. Run on `push` only for the default branch.** Pull requests keep their own run. | 2 min per push to a pull request (4 → 2) | A branch with no pull request is no longer checked |
| **2. Do not deploy when only `docs/` changed** | 3 min per documentation merge (5 → 2) | Staging no longer has the very last commit, but its app is the same |
| **3. Put `architecture` and `test` in one job** | 1 min per run | One red name for two different problems, and a ruleset to change |

**I would do 1 and 2, not 3.** Two names tell at once whether a boundary or a behaviour is broken, and that is worth one minute.

For change 2, the condition must be on the deploy job only. If a path filter skips the whole workflow, the required checks [stay pending](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks) and the pull request cannot merge.

**I would spend part of the saving on the image test of section 2.** The build takes 39 to 48 s in our deploys, so the job should count 1 or 2 min per push (an estimate: it has not run on GitHub). That is no more than change 1 saves, and one broken deploy costs 16 min.

None of these changes is made yet: the durations above are those of the pipeline as it is.
