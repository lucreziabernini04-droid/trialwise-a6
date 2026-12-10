# A6 · Feasibility results (aggregated)

Full slides: [A6 deck](../../docs/decks/A6_decide.pdf), slides 10–11 and appendix E–F.
Only counts are published here: no emails, labels or per-email results leave the inbox owner's laptop.

**Setup.** 738 emails hand-labelled by their owners, from 3 inboxes, 271 real subscription events.
The pipeline was built on the dev set; the two other inboxes were never seen while building it.
Criteria were **not** frozen before this first evaluation, so these results are descriptive.

## Detection and extraction

| Inbox | Emails · events | Recall (95% CI) | Precision (95% CI) | Price · date correct | Service name correct |
|---|---|---|---|---|---|
| Dev set (built on it) | 242 · 111 | 95% · 106/111 (90–98%) | 82% · 106/130 (74–87%) | 96% · 98% | 41% · 43/106 |
| Unseen inbox #1 | 178 · 17 | 47% · 8/17 (26–69%) | 53% · 8/15 (30–75%) | 3/3 · 1/1 | 8/8 |
| Unseen inbox #2 | 318 · 143 | 92% · 132/143 (87–96%) | 79% · 128/163 (72–84%) | 97% · 98% | 39% · 52/135 |
| Held-out pooled (#1 + #2) | 496 · 160 | 88% · 140/160 (81–92%) | 76% · 136/178 (70–82%) | — | — |

Service name pooled over the dev set and inbox #2: 95/241 = 39% (95% CI 33–46%).
Recall = share of real events found. Precision = share of alerts that were real events.

## Error diagnosis

| Finding | Evidence |
|---|---|
| Inbox #1, missed events | All 9 misses were payment-failure emails from one service, dropped by the keyword filter before the model saw them |
| Inbox #1, false alarms | All 7 were promotional emails from one service |
| Service name, dev set | 60 of 63 "wrong" names were the right product with different wording (plan, prefix, version); 1 store named instead of the service; 2 where only the operator appeared in the email |
| Service name, inbox #2 | 73 right product, different wording; 5 store or payment channel named instead of the service (App Store, Google Play, PayPal); 3 where only the operator appeared |

During A7 development, after treating spelling variants of the same product as one
([`names.py`](../../names.py)), "right product" accuracy was 97% (103/106) on the dev set and
94% (124/132) on inbox #2. These are tuning results on inboxes we built on, not a test.
These fixes and the new pre-filter are what A7 tests on inboxes never seen before: see [`../a7/`](../a7/).

## Cost and viability

| Measure | Value | Status |
|---|---|---|
| LLM cost | under CHF 0.50 per 1,000 emails; about CHF 0.001 per user per month | Rough estimate from Groq's public prices |
| Pricing screen | 8 of 15 chose a paid option = 53% (95% CI 30–75%); top pick CHF 14.90/year | Stated, self-selected choice; not a payment |
