# Evidence

What each image proves, and the pull request it comes from.

| Point | Image | What it proves | Link |
|---|---|---|---|
| C1 | [c1-shared-queue-57min.jpeg](c1-shared-queue-57min.jpeg) | On the admin dashboard, two surveys are being summarised: the robot button of one of them says "encore environ 57 min". One survey alone says 28 min: the estimate counts the whole shared queue. Photo of the screen, demo data. | [PR #2](https://github.com/mbaissas/oceens-cws-2026/pull/2) |
| C2.a | [pr4-architecture-red-blocked.png](pr4-architecture-red-blocked.png) | The `architecture` job is red on a real mistake: a router imports a private name of `summary_progress`. The `[FAIL]` line is in the [job's log](https://github.com/mbaissas/oceens-cws-2026/actions/runs/52770131114/job/163332508775). | [PR #4](https://github.com/mbaissas/oceens-cws-2026/pull/4), closed without a merge |
| C2.b | [pr5-test-red-blocked.png](pr5-test-red-blocked.png) | The `test` job is red on a real mistake: the estimate forgot the other surveys, 28 min instead of 57 ([job's log](https://github.com/mbaissas/oceens-cws-2026/actions/runs/52773113333/job/163342669640)). The next commit fixed it and the job went green. | [PR #5](https://github.com/mbaissas/oceens-cws-2026/pull/5), merged once green |
| C2.c | [ruleset.png](ruleset.png) | The ruleset on the default branch requires `architecture` and `test`. | [PR #4](https://github.com/mbaissas/oceens-cws-2026/pull/4) and [PR #5](https://github.com/mbaissas/oceens-cws-2026/pull/5) |
| C2.c | [pr4-architecture-red-blocked.png](pr4-architecture-red-blocked.png) | The ruleset at work: one required job is red, so the merge button is disabled. | [PR #4](https://github.com/mbaissas/oceens-cws-2026/pull/4) |
