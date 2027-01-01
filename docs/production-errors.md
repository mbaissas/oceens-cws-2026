# Production errors: what we measured, and what we fix first

On 1 January 2027, from 15:02 UTC, production ran with four errors, added on purpose by [PR #14](https://github.com/mbaissas/oceens-cws-2026/pull/14). This document ranks them with what PostHog measured (C3.c), says which one we leave for later (C3.d), proves the first fix (C3.e), and corrects a signal that misled us (C3.f).

**The traffic is simulated**: one person, signed in with demo accounts. We chose how many times each page was opened. Who each error reached, and what it cost them, is what we observed. People are named here by their role, and their emails are hidden on the screenshots.

## 1. What production measured

| Error | Route | Occurrences | Users in PostHog | Real people | Requests | Rate |
|---|---|---|---|---|---|---|
| 1. The export fails (`IndexError`) | `GET /api/surveys/{id}/export` | 10 | 2 | 2 | 15 | 67 % |
| 2. The answers are lost (`KeyError: 4`) | `POST /api/surveys/{id}` | 5 | 5 | 5 | 6 | 83 % |
| 3. The price is missing (`MissingPriceError`) | None: the summaries daemon | 121 in 62 min | 1 | 0 | None | About 1 per poll |
| 4. The thread fails (`KeyError: 'stats'`) | `GET /api/surveys/{id}/visualisation` | 8 | **8** | **1** | 8 | 100 % |

- **Occurrences and users** come from PostHog Error tracking ([screenshot](evidence/c3d-error-list-after-1h.png)).
- **Requests** come from PostHog Logs, one line per request. We opened the lines and removed two that only looked like the route: the one that added the students, and a CSS file.
- **Rate** = errors ÷ requests on the route.

**Can we trust the count of requests?** Not at first: some batches of logs timed out and could be lost. [PR #15](https://github.com/mbaissas/oceens-cws-2026/pull/15) fixed it. Then we sent 20 known requests to production, and found 20 in the logs.

## 2. The ranking (C3.c)

We rank by the real people reached and what the error costs them, then by the rate.

| Rank | Error | Why |
|---|---|---|
| **1** | 2. The answers are lost | 5 people, and each one loses all their answers |
| **2** | 1. The export fails | 2 people, the administrator and the programme manager, cannot export one survey. The answers are still there. |
| **3** | 4. The thread fails | 1 person, who sees nothing: the page is displayed |
| **4** | 3. The price is missing | No person: the only "user" is the daemon |

**We fix error 2 first.** It does not have the highest rate, but it reaches the most people and costs them the most. The student also gets a message they cannot understand ([screenshot](evidence/c3a-student-500.png)).

**Three other ways to sort would have misled us:**

| Sorted by | First | Why it misleads |
|---|---|---|
| Occurrences | Error 3: 121 in about an hour | It reaches nobody |
| Users in PostHog | Error 4 | One person, counted 8 times ([screenshot](evidence/c3f-thread-users.png)) |
| PostHog's severity | Error 1, "High" | PostHog gives the lost answers "Medium": it does not know what an error costs |

## 3. Left for later: error 3, the missing price (C3.d)

- **The decision:** we do not fix it now.
- **The data behind it:** its only user is `oceens-summaries`, the daemon's own name ([screenshot](evidence/c3d-missing-price.png)). No person is reached. The daemon catches the error and goes on, so the summaries are still made; only their cost is missing.
- **What it costs:** one error every 30 s (121 between 15:27 and 16:29 UTC, when we put the price back), so about 2,880 a day and 86,400 in 30 days. That is 86 % of PostHog's [100,000 free errors a month](https://posthog.com/docs/error-tracking/pricing). The number is high, but it does not grow: it is the same every day.
- **What would bring it back:** someone needs the costs page, or the error fills the free quota.

## 4. The fix of error 2, proved in production (C3.e)

**The fix went through the pipeline:**

| Step | When (UTC) | What happened |
|---|---|---|
| [PR #16](https://github.com/mbaissas/oceens-cws-2026/pull/16) | 1 January, 16:09 to 16:11 | A test red with the same `KeyError` as production, then the fix. `architecture` and `test` green. |
| [Run #43](https://github.com/mbaissas/oceens-cws-2026/actions/runs/53163930239) | 16:11 to 16:14 | `deploy to staging` green, with commit `ede8af2` |
| [Promotion #6](https://github.com/mbaissas/oceens-cws-2026/actions/runs/53166941957) | 16:35 to 16:37 | The image staging ran goes to production |

A green pipeline only says that the fix ships. So we sent the same answers again in production, with the same five students (11 to 15): one by the form, four from the console.

| | Before the Promotion | After the Promotion |
|---|---|---|
| Answers sent without an optional question | 5 | 5 |
| Answered `500` | 5 | **0** |
| Answered `200` | 0 | **5** |
| `KeyError: 4` in Error tracking | 5 | **0 new**, still 5 in all |

- **The requests kept coming**: five `POST /api/surveys/1` between 16:44 and 16:47, all `200` ([screenshot](evidence/c3e-requests-after.png)). Without them, "no error" could mean that nobody sent anything.
- **The error stopped**: its last occurrence is from before the Promotion ([screenshot](evidence/c3e-error-gone.png)).
- **The student sees it too**: an error message [before](evidence/c3a-student-500.png), a confirmation [after](evidence/c3e-student-saved.png).

**What the fix does not do:** the answers lost before it stay lost. Production never saved them.

## 5. The signal that misled: one person counted as 8 users (C3.f)

**The signal:** on error 4, PostHog showed 8 users. One person had opened the charts page 8 times. Each error carried a new random id instead of an email ([screenshot](evidence/c3f-thread-users.png)). Sorted by users, this error would have come first, ahead of the lost answers.

**The cause:** the page starts a thread to compute the statistics again. The user's email is in the context of the request, and a thread does not take that context. With no email, PostHog's SDK gives each error a random id.

**The change that would have prevented it:** [PR #17](https://github.com/mbaissas/oceens-cws-2026/pull/17) gives the thread the email of the person who opened the page. The thread then works inside [`user_context(email)`](https://github.com/mbaissas/oceens-cws-2026/blob/425ab856b2f782cbd8f04a79df91ba8db63426b9/src/oceens/production_signals.py#L100-L109). Its test was red first, with random ids.

It reached production by [run #46](https://github.com/mbaissas/oceens-cws-2026/actions/runs/53171476085), then [Promotion #7](https://github.com/mbaissas/oceens-cws-2026/actions/runs/53172001672), at 17:19 UTC on 1 January. Then two people opened the page again:

| | Before the Promotion | After the Promotion |
|---|---|---|
| Visits to the page | 8 | 10 |
| Errors | 8 | 10 |
| Real people | 1 | 2 |
| Users in PostHog | **8** | **2** |
| Who they are | 8 random ids | The administrator (8 errors) and the programme manager (2 errors) |

PostHog's count is now the real one ([the list](evidence/c3f-error-list-after.png), [each error with its person](evidence/c3f-thread-users-after.png)).

**The error itself is still there, on purpose.** PR #17 corrects who the error is counted for, not the `KeyError: 'stats'`. It is third in the ranking, and the page is still displayed.

## 6. Limits

- **The proof is small**: five sendings, a few minutes after the Promotion. They all failed before and all pass now, but real traffic over several days would say more.
- **The rates depend on our choices.** For error 2, one student sent the form by hand and four sent the same request from the browser's console. The only request that passed also came from the console. Through the form, every sending fails: it always hides an optional question.
- **No summary was generated in production** during this test. That the daemon goes on after error 3 comes from its code.
- **PostHog can be late:** error 4 first showed 4 occurrences, then 8 a few minutes later.
