# Design Document: how soon a survey's summaries are ready

## 1. Requirement

**One survey's summaries are ready in at most 1 h 30**, counted from the click on "generate".

## 2. Assumptions

| | Assumption | Value | Why |
|---|---|---|---|
| A | Jobs per survey | **85** | Counted on the demo survey: each of the 4 demo surveys seeded by this repository gives 85 jobs. That is 79 jobs for 27 module-teacher pairs, plus 6 survey-wide questions. The course assumes 45: 3 open questions × 12 modules × 1.2 teachers, plus about 2 survey-wide questions. |
| B | Time for one job, typically | **20 s** | Measured by the course on a median-sized job: 18.6 s, rounded up (EPF-MDE/OceENS#105). |
| C | Programmes clicking "generate" the same evening | **10** | Managers ask at the last moment, so the clicks cluster. |
| D | Longest acceptable wait for one survey | **1 h 30** | The requirement above. |

## 3. Facts in the code

Line numbers are those of commit `9e752ab`.

| Fact | Where |
|---|---|
| One job per question, module and teacher that has open answers | `src/oceens/routers/summaries.py`, lines 77 to 82 |
| The daemon takes the first waiting job, from any survey: one shared queue, one job at a time | `src/oceens/summaries_generator_daemon.py`, lines 317 to 319 |
| The daemon waits up to 120 s for the model on one job | `src/oceens/summaries_generator_daemon.py`, line 51 |
| When the queue is empty, the daemon sleeps 30 s before looking again | `src/oceens/summaries_generator_daemon.py`, lines 49 and 322 |

## 4. Calculation

| Case | Calculation | Result | Fits 1 h 30? |
|---|---|---|---|
| One survey alone, typical | 85 jobs (A) × 20 s (B) = 1,700 s | about **28 min** | Yes |
| One survey alone, worst case | 85 jobs (A) × 120 s = 10,200 s | **2 h 50** | No |
| Campaign evening, typical | 10 surveys (C) × 85 jobs (A) = 850 jobs, × 20 s (B) = 17,000 s | about **4 h 43** | No |

The daemon's sleep can add up to 30 s to a survey that starts on an empty queue.

## 5. Conclusion

- **One survey alone fits at the typical speed**, with about an hour to spare.
- **It no longer fits if every job takes the full 120 s**: the wait is then nearly twice the limit.
- **A campaign evening does not fit, even at the typical speed.** All surveys share one queue, so the last survey waits for all 850 jobs.
