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

## 6. The seam that holds the number

### Today: the counting is copied three times

The same query on the `summaries` table appears three times in `src/oceens/routers/pages.py`:

| Dashboard | Line |
|---|---|
| Programme manager | 361 |
| Facilitator | 802 |
| Admin | 980 |

None of them estimates a time left. The survey list, `src/oceens/templates/template_parts/part_show_surveys.html`, decides by itself when a survey is finished (line 338) and shows only a count, such as "12/85" (line 343).

### The design: one module, `summary_progress`

The module offers one function, `progress`. Its interface is:

- **Given:** the database session and a survey.
- **Returned:** the summaries done, the total, the errors, the estimated time left, and whether the survey is finished.

It hides three things from the pages:

- the time for one job, 20 s (assumption B);
- how the queue is counted;
- that every survey shares the queue, so the estimate counts the waiting jobs of all surveys.

The module holds the 20 s, not the 1 h 30. The 1 h 30 is the limit the estimate is compared with.

### Why it earns its place

- **By locality, first.** The counting and the 20 s live in one place. If a job takes 40 s tomorrow, one line changes. Without the module, each of the three dashboards has to be changed.
- **By leverage, too.** The same interface works with the real database in production and with a fake one, in memory, in the test.

The module does not make the summaries faster. It tells the programme manager whether to wait or go home.
