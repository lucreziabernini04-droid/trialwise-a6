# A7 decision criteria

**These are the criteria we presented and froze in the A6 deck** (slide 17 "How we will know it
worked" and the appendix "Re-test criteria, frozen before the run"). This file only writes them down
next to the code and fixes the details needed to compute them. It is committed on Sun 6 Dec 2026,
**before** the held-out inboxes (Jakub, Tobias) are run; the git history is the proof.

## What is tested

- **Engine:** the frozen pipeline, tag `a7-frozen` (`pipeline.py` 7cc982a79b, `names.py` a46053a562,
  `privacy.py` c4b860c303, `prefilter.py` a1e2c18334).
- **Dev set** (built and tuned on it): Lucrezia, Leslie, Era. Reported separately, **not** used for the decision.
- **Held-out set** (never seen by the pipeline): Jakub, Tobias. **The decision uses only these two
  inboxes, pooled.** Each person labels their own inbox.
- **Computed by** `a7_metrics.py` (evaluation only, it does not touch the pipeline).

## Primary metric (from A6)

**Alerts with service, price and charge date all correct.**

| | Rule |
|---|---|
| **Success** | lower bound of the 95% Wilson interval **above 70%**, and pooled recall **≥ 80%** |
| **Failure** | upper bound of the 95% interval **below 70%** |
| **Inconclusive** | anything in between |

Examples (A6 appendix): with 50 alerts, success needs 42+ correct, failure is 28 or fewer.

**Why 70%** (as stated in A6): in one public test on 100 receipts, GPT-4o scored about 84–85% per
field (Braintrust Team, 2026). Our unit is stricter, because all three fields must be right in the
same alert, so we set the bar below the per-field benchmark. **70% and the 80% recall floor are team
decisions, not external standards.**

**Why the lower bound:** success only if the whole interval is above the bar, not just the average,
so a lucky small sample cannot pass.

## Definitions (fixed before the held-out run)

- **Alert:** an email the system flags that is a real subscription event (started, ending, renewing,
  charged, cancelled, price change). False alarms are measured by precision (supporting KPI), as in
  the receipt benchmark the bar is based on, where every item is a real receipt.
- **Service correct:** the right product, as the user would recognise it ("Spotify Premium" for
  "Spotify" is correct; "Apple" for "iCloud+" is not). Rule in `names.same_product`, written on 1 Dec,
  before this test. The exact-wording score is reported too.
- **Price / date correct:** labelled `ok`, or `n/a` when the email does not contain it and the model
  left it empty. `wrong` is wrong.
- **Recall:** real subscription emails found / all real subscription emails, pooled over the held-out inboxes.

## Decision (from A6)

| Result | Next step |
|---|---|
| Success | Test the real Google consent flow with volunteers, and plan verification |
| Rules alone meet the bar | Drop the LLM: cheaper, and no third-party data flow |
| Failure | Hybrid: users add trials, the system suggests. If even that fails: Path A |
| Inconclusive | Add more unseen inboxes before changing anything else |

Note: the rules-only baseline (keyword filter) can find emails but extracts no service, price or date,
so on this metric it cannot meet the bar by itself; we report its recall and precision on the same
labels to show what the LLM adds.

## Supporting KPIs (from A6)

Precision and recall · accuracy per field · false alarms per inbox per month · rules-only baseline on
the same labels · cost per user per month · accuracy with vs without redaction (only if time allows).

## Guardrails (from A6)

Own inboxes, with consent · redaction audit on every held-out dry run · raw emails deleted after
labelling · **a privacy breach overrides success**: any personal item (name, address, phone, account
or contract number) left in `sent_preview.jsonl` after the tester's fixes → not a success, whatever
the accuracy.

## What we will not do

- No change to the prompt, keywords or rules after seeing held-out results. Fixes inspired by
  held-out errors go into a new version and need a **new** held-out inbox.
- No removing "hard" emails from the held-out sets.
- No reporting dev and held-out numbers as if they were one test.

## Reference

Braintrust Team. (2026). Receipt extraction benchmark (as cited in our A6 deck).
