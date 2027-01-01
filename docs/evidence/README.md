# Evidence

What each image proves, and the pull request it comes from.

| Point | Image | What it proves | Link |
|---|---|---|---|
| C1 | [c1-shared-queue-57min.jpeg](c1-shared-queue-57min.jpeg) | On the admin dashboard, two surveys are being summarised: the robot button of one of them says "encore environ 57 min". One survey alone says 28 min: the estimate counts the whole shared queue. Photo of the screen, demo data. | [PR #2](https://github.com/mbaissas/oceens-cws-2026/pull/2) |
| C2.a | [pr4-architecture-red-blocked.png](pr4-architecture-red-blocked.png) | The `architecture` job is red on a real mistake: a router imports a private name of `summary_progress`. The `[FAIL]` line is in the [job's log](https://github.com/mbaissas/oceens-cws-2026/actions/runs/52770131114/job/163332508775). | [PR #4](https://github.com/mbaissas/oceens-cws-2026/pull/4), closed without a merge |
| C2.b | [pr5-test-red-blocked.png](pr5-test-red-blocked.png) | The `test` job is red on a real mistake: the estimate forgot the other surveys, 28 min instead of 57 ([job's log](https://github.com/mbaissas/oceens-cws-2026/actions/runs/52773113333/job/163342669640)). The next commit fixed it and the job went green. | [PR #5](https://github.com/mbaissas/oceens-cws-2026/pull/5), merged once green |
| C2.c | [ruleset.png](ruleset.png) | The ruleset on the default branch requires `architecture` and `test`. | [PR #4](https://github.com/mbaissas/oceens-cws-2026/pull/4) and [PR #5](https://github.com/mbaissas/oceens-cws-2026/pull/5) |
| C2.c | [pr4-architecture-red-blocked.png](pr4-architecture-red-blocked.png) | The ruleset at work: one required job is red, so the merge button is disabled. | [PR #4](https://github.com/mbaissas/oceens-cws-2026/pull/4) |
| C2.d | [c2d-deploy-staging-green.png](c2d-deploy-staging-green.png) | `deploy to staging` starts only once `architecture` and `test` have passed, and it is green. It builds one image, tagged with the commit `29d45b2` ([job's log](https://github.com/mbaissas/oceens-cws-2026/actions/runs/52814176294/job/163483485781)). | [PR #8](https://github.com/mbaissas/oceens-cws-2026/pull/8) |
| C2.e | [c2e-staging-red.png](c2e-staging-red.png) | A wrong start command, merged on purpose: `architecture` and `test` are green, `deploy to staging` is red after 13 min ([job's log](https://github.com/mbaissas/oceens-cws-2026/actions/runs/52969386799/job/164001537516)). | [PR #10](https://github.com/mbaissas/oceens-cws-2026/pull/10) |
| C2.e | [c2e-promotion-skips-red.png](c2e-promotion-skips-red.png) | The Promotion, started while staging was down: it skips the red run #25 and takes run #22, the last green deploy. Production stayed on `9c6ab57`. | [Promotion #2](https://github.com/mbaissas/oceens-cws-2026/actions/runs/52973029474) |
| C2.f | [c2f-pr10-green-but-broken.png](c2f-pr10-green-but-broken.png) | What the pipeline does not see: PR #10 can merge with all its checks green, but its app cannot start. The test that would have caught it is in [pipeline.md](../pipeline.md#2-what-the-pipeline-does-not-see-c2f). | [PR #10](https://github.com/mbaissas/oceens-cws-2026/pull/10), fixed by [PR #11](https://github.com/mbaissas/oceens-cws-2026/pull/11) |
| C2.g | No image | What one push would cost on a private repository, from our real durations, and how to reduce it. | [pipeline.md](../pipeline.md#3-what-a-push-costs-on-a-private-repository-c2g) |

## C3: errors in production

The analysis is in [production-errors.md](../production-errors.md). The traffic is simulated, with demo accounts. PostHog needs a password, so its pages are shown here as screenshots. Users' emails are hidden (`o•••@epf.fr`) and so are IP addresses; people are named by their role.

| Point | Image | What it proves | Link |
|---|---|---|---|
| C3.a | [c3a-student-500.png](c3a-student-500.png) | In production, student 11 sends their answers and gets an error they cannot understand. All the tests were green: only production showed it. | [PR #14](https://github.com/mbaissas/oceens-cws-2026/pull/14) |
| C3.b | [c3b-error-user.png](c3b-error-user.png) | Each error of a page carries the email of the signed-in user, set by `request_context()`. From top to bottom: the programme manager (4 errors), the administrator (6), then students 15 to 11 (1 each). | [production_signals.py](https://github.com/mbaissas/oceens-cws-2026/blob/ede8af2386f06aa6511973c7c00bffd567f57183/src/oceens/production_signals.py#L74-L84) |
| C3.b | [c3d-missing-price.png](c3d-missing-price.png) | The daemon works for no signed-in user: its errors carry its own name, `oceens-summaries`. | [summaries_generator_daemon.py](https://github.com/mbaissas/oceens-cws-2026/blob/ede8af2386f06aa6511973c7c00bffd567f57183/src/oceens/summaries_generator_daemon.py#L388) |
| C3.b | [c3b-logs-staging.png](c3b-logs-staging.png) | The app and the daemon send their logs under two names, with their environment. | [PR #13](https://github.com/mbaissas/oceens-cws-2026/pull/13) |
| C3.c | [c3c-error-list.png](c3c-error-list.png) | The four errors, with their occurrences and users, a few minutes after we caused them. PostHog gives the export "High" and the lost answers "Medium". | [The ranking](../production-errors.md#2-the-ranking-c3c) |
| C3.c | [c3-logs-timeouts-fixed-staging.png](c3-logs-timeouts-fixed-staging.png) | The logs can be trusted to count requests: the timeouts that could lose some stopped in staging after the fix. | [PR #15](https://github.com/mbaissas/oceens-cws-2026/pull/15) |
| C3.d | [c3d-error-list-after-1h.png](c3d-error-list-after-1h.png) | The missing price: 121 occurrences in 62 minutes, always at the same rate, and 1 user, the daemon. Left for later. | [The decision](../production-errors.md#3-left-for-later-error-3-the-missing-price-c3d) |
| C3.e | [c3e-requests-after.png](c3e-requests-after.png) | After the Promotion, the five sendings that failed before are answered `200`. | [Promotion #6](https://github.com/mbaissas/oceens-cws-2026/actions/runs/53166941957) |
| C3.e | [c3e-error-gone.png](c3e-error-gone.png) | The error of the lost answers stays at 5 occurrences, all from before the fix. | [PR #16](https://github.com/mbaissas/oceens-cws-2026/pull/16) |
| C3.e | [c3e-student-saved.png](c3e-student-saved.png) | Student 11 now gets a confirmation. | [The proof](../production-errors.md#4-the-fix-of-error-2-proved-in-production-c3e) |
| C3.f | [c3f-thread-users.png](c3f-thread-users.png) | The signal that misled: one person opened the charts page 8 times, and PostHog counts 8 users, each with a random id. | [The cause](../production-errors.md#5-the-signal-that-misled-one-person-counted-as-8-users-c3f) |
| C3.f | [c3f-error-list-after.png](c3f-error-list-after.png) | After the change, two people opened the page 10 times: 10 occurrences, 2 users. | [Promotion #7](https://github.com/mbaissas/oceens-cws-2026/actions/runs/53172001672) |
| C3.f | [c3f-thread-users-after.png](c3f-thread-users-after.png) | Each of the 10 errors carries the email of the person who opened the page: 2 for the programme manager, 8 for the administrator. No random id is left. | [PR #17](https://github.com/mbaissas/oceens-cws-2026/pull/17) |
