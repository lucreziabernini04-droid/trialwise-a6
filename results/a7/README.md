# A7 · Test of the frozen pipeline

> **Verdict: Success.** On the two held-out inboxes, pooled, 38 of 40 alerts had service, price and next
> charge date all right (95%, 95% CI 83–99%) and recall was 93%; both privacy audits were clean.
> **Readiness decision:** ready for a limited pilot, not for launch.

**Learning question.** Does the frozen pipeline find subscription events and get service, price and next
charge date right on inboxes it was never tuned on, while sending no personal data to the model?

**Primary risk.** Feasibility. Ethics/privacy is checked in the same run.

## What was frozen

- Pipeline version: git tag `a7-frozen` (commit `1db5acd`, 6 Dec 2026). Fingerprints of the four frozen
  files are in [CRITERIA.md](../../CRITERIA.md) and in every run log; the held-out owners' fingerprint
  screenshots are in this folder.
- Dev inboxes (used to improve the pipeline): Dev 1 (Lucrezia), Dev 2 (Leslie), Dev 3 (Era).
- Held-out inboxes (never seen): Jakub and Tobias, pooled. Each owner labels their own inbox from the email,
  not from the model's output.
- Scoring: `a7_metrics.py`, same rules for everyone. Only its counts leave the owner's laptop.

## Criteria, fixed before the run

Full text and sources: [CRITERIA.md](../../CRITERIA.md).

| | Rule |
|---|---|
| Primary metric | Alerts with service, price and charge date all correct, pooled over the held-out inboxes |
| Success | Lower bound of the 95% Wilson interval above 70% **and** pooled recall ≥ 80% |
| Failure | Upper bound below 70% |
| Inconclusive | Anything in between |
| Privacy guardrail | Any personal item left in what is sent to the model overrides success |
| Baseline | Keyword rules alone (every email that passes the filter counts as an alert) |

## Results

| Inbox | Role | All fields right (95% CI) | Recall | Precision | Rules alone, precision | Privacy audit |
|---|---|---|---|---|---|---|
| **Held-out pooled** | **Decides A7** | **38/40 = 95% (83–99%)** | **40/43 = 93%** | **40/54 = 74%** | **42/765 = 5%** | **2 of 2 clean** |
| Held-out A (Jakub) | Held-out, partial run | 8/9 = 89% (56–98%) | 9/9 = 100% | 9/13 = 69% | 9/510 = 2% | Clean |
| Held-out B (Tobias) | Held-out | 30/31 = 97% (84–99%) | 31/34 = 91% | 31/41 = 76% | 33/255 = 13% | Clean |
| Dev 1 (Lucrezia) | Dev | 95/106 = 90% (82–94%) | 106/111 = 95% | 106/123 = 86% | 108/183 = 59% | Clean |
| Dev 2 (Leslie) | Dev | 123/132 = 93% (88–96%) | 134/143 = 94% | 134/150 = 89% | 141/174 = 81% | Clean |
| Dev 3 (Era) | Dev | 17/17 = 100% (82–100%) | 17/17 = 100% | 17/17 = 100% | 17/41 = 41% | Clean |

Pooled held-out, per field: right product 39/40 = 98%, price 39/40 = 98%, next charge date 40/40 = 100%.
Full output of `a7_metrics.py --pool`: [heldout_pooled.txt](heldout_pooled.txt).

**Held-out errors.** 2 of 40 alerts wrong (1 price; 1 service where only the operator was named) · 3 missed
(1 dropped by the keyword filter) · 14 false alarms, all marketing emails.

**Limits.** Two held-out inboxes from team members, 40 alerts: a success justifies a limited pilot, not a
launch. Held-out A is a partial run: 238 labelled billing-like emails were not analysed, so its counts cover
628 of 866 labelled emails. The verdict holds unless 8 or more of those are real events and all are missed.
Recall counts only emails found by each owner's Gmail search (words fixed before the run), not whole inboxes.

## Files in this folder

| File | What it is |
|---|---|
| [heldout_pooled.txt](heldout_pooled.txt) | Output of `a7_metrics.py --pool` over the two held-out inboxes |
| `heldout_jakub_*`, `heldout_tobias_*` | Count files, app result screens and fingerprint screenshots of the held-out runs |
| `dev1_lucrezia_*`, `dev2_chen_*`, `dev3_era_*` | Count files of the dev runs |

Every file holds counts only: no email, label or per-email result.
