# Trialwise

**Trialwise finds forgotten free trials and subscriptions in your billing emails and warns you before the
charge, while you can still cancel.** No bank link; the user decides every action.

Group 8 · CS-500 AI Product Management · EPFL · Fall 2026 ·
Era Aliu, Lucrezia Bernini, Jakub Lukaszewski, Chen Leslie Yuyang, Tobias Strande

## The problem

Digital consumers lose money on trials that silently convert into paid subscriptions, and spend mental
effort tracking them. In our 10 interviews (age 20–27, 3+ subscriptions), most people had an unwanted charge,
and even careful users kept workarounds such as calendar reminders.
**Target user:** people who start free trials and already track them by hand.

## How we got here

We tested the assumption that would end the product if it were wrong, and paid for costlier evidence only
when the result justified it. Decision criteria were fixed before every test.

| Step | Question | Result | Decision |
|---|---|---|---|
| A1–A2 | Which problem is worth solving? | 12 problems → 10 interviews → Subscription Fatigue | THE Problem |
| A3 | Will people act? | 3,067 TikTok views → 26 visits → 13 sign-ups (0 from TikTok) | Inconclusive |
| A4 | Will they grant inbox access? | 10 of 17 chose "Connect" = 59% (95% CI 36–78%), n < 30 | Inconclusive, Path B |
| A5 | Will they actually tap Allow? | 10 of 16 = 63% (95% CI 39–82%) vs 30% bar | Success |
| A6 | Can the system deliver? | Recall 95% dev; 47% and 92% on unseen inboxes; service name right 39% | Path B: de-risk the model |
| A7 | Is it ready for the next step? | Frozen pipeline on 2 never-seen inboxes: 38/40 alerts fully right = 95% (CI 83–99%), recall 93%, 2 of 2 privacy audits clean | Success: ready for a limited pilot |

Every row, with its decision criteria, their sources and links to the evidence: **[docs/journey.md](docs/journey.md)**.

## What is in this repository

| Where | Contents |
|---|---|
| Repository root | The detection system we built and tested (`pipeline.py`, `prefilter.py`, `privacy.py`, `names.py`), the labelling app (`app.py`), the A7 criteria ([CRITERIA.md](CRITERIA.md)), the test guide ([TEST_GUIDE.md](TEST_GUIDE.md)) and the scoring script (`a7_metrics.py`) |
| [`demo/`](demo/) | The Demo Day app: read-only Gmail sign-in on synthetic emails, running the frozen pipeline |
| [`docs/`](docs/) | The presentations we submitted (A1–A7), the PRD & roadmap, the decision journey, the privacy note, how to run the pipeline |
| [`discovery/`](discovery/) | Evidence from the user tests: A3 landing page, A4 concept form, A5 consent prototype |
| [`results/`](results/) | Aggregated results only: [A6 feasibility](results/a6/), [A7 test](results/a7/) |

The version tested in A7 is the git tag **`a7-frozen`**. Its file fingerprints are listed in
[CRITERIA.md](CRITERIA.md) and written in every run log.

## How the system works

Gmail export or read-only sign-in → keyword filter and pre-filter (non-billing emails never leave the laptop) →
redaction of personal data → LLM extraction (`gpt-oss-120b` on Groq, zero retention) → name matching →
upcoming charges with service, price and next charge date. Details: [docs/privacy_note.md](docs/privacy_note.md).

To run it on your own Gmail export: **[docs/running_the_pipeline.md](docs/running_the_pipeline.md)**.
To run the demo: **[demo/README.md](demo/README.md)**.

## Data and privacy

No email, label or per-email result is in this repository: `.gitignore` blocks them, and only counts are
published. Survey and session data appear only as aggregated numbers or anonymised IDs.
