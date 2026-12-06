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

In A6 we called 70% and 80% "team decisions". The thresholds do not change; this is the reasoning
behind them.

**Why 70% of alerts fully correct**

1. **Below 70%, an assistant is worse than none.** A meta-analysis of imperfect alerting and
   diagnostic automation found that 70% reliability is the crossover point: below it, people
   using the automation performed worse than people with no automation at all (Wickens & Dixon,
   2007). Trialwise is this kind of tool: the user acts on its alerts instead of checking every
   email. Below 70% they would be better off tracking subscriptions by hand.
2. **It is reachable but not easy for today's models.** In a public test on 100 receipts, GPT-4o
   got about 84–85% of each field right (Braintrust Team, 2026). We need three fields right in the
   same alert. If the errors were independent, that gives about 0.85³ ≈ 61%; if they always came
   together, 85%. 70% sits in between: a model has to do better than three independent guesses,
   without needing to be perfect.
3. **The lower-bound rule makes it stricter.** Success only if the whole 95% interval is above 70%,
   not just the average, so a lucky small sample cannot pass.

**Why a recall floor of 80%**

1. **A miss is the expensive error.** A missed alert is a charge the user pays: in our interviews,
   €25 lost on an unused AI trial, about CHF 220 in a year. A false alarm costs a few seconds to
   dismiss. So, besides accuracy, we need a separate guard on misses.
2. **Too many misses and people stop relying on the alerts.** With miss-prone alerting systems,
   people stop relying on the system and go back to checking everything themselves (Dixon &
   Wickens, 2006). That would cancel Trialwise's value, which is removing the tracking effort (our
   A2 value hypothesis). In a study of an imperfect conflict-alerting system for pilots, the alerts
   still helped as long as reliability stayed high, above 80% (Xu, Wickens & Rantanen, 2007).
3. **Why not higher.** Recall changed a lot from inbox to inbox in A6 (47% to 95% before the
   fixes), mostly because of language and email types the keyword filter does not know. 80% is
   demanding for inboxes the pipeline has never seen, without making the test impossible. Above the
   floor, the primary metric decides.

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

## References

Braintrust Team. (2026). Receipt extraction benchmark (as cited in our A6 deck).

Dixon, S. R., & Wickens, C. D. (2006). Automation reliability in unmanned aerial vehicle control: A
reliance-compliance model of automation dependence in high workload. *Human Factors, 48*(3), 474–486.

Wickens, C. D., & Dixon, S. R. (2007). The benefits of imperfect diagnostic automation: A synthesis
of the literature. *Theoretical Issues in Ergonomics Science, 8*(3), 201–212.

Xu, X., Wickens, C. D., & Rantanen, E. M. (2007). Effects of conflict alerting system reliability
and task difficulty on pilots' conflict detection with cockpit display of traffic information.
*Ergonomics, 50*(1), 112–130.
