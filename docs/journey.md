# Trialwise: the A1 → A7 decision journey

Trialwise finds free trials and subscriptions in a user's billing emails and warns before the charge,
while cancelling is still possible. This page links every decision to the evidence behind it.
All numbers come from the presentations we submitted, in [`decks/`](decks/).

**Course logic we followed:** test the assumption that would end the product if it were wrong, and move
from cheap evidence to costly evidence only when the result justified it.
Decision criteria were frozen before each test; from A4 on, success means the 95% Wilson interval
lies entirely above the bar.

| Step | Question | Test | Result | Decision | Evidence |
| --- | --- | --- | --- | --- | --- |
| A1 | Which problems are worth exploring? | Desk research, observation, conversations | 12 problems; shortlist FOMO, AI Trust & Bias, lake monitoring | Explore further | [A1 deck](decks/A1_problem_portfolio.pdf) |
| A2 | Which one is THE Problem? | 10 interviews on past behaviour (age 20–27, 3+ subscriptions) | Most had an unwanted charge; even careful users keep workarounds | Subscription Fatigue; 3 hypotheses (behaviour, privacy, precision) | [A2 deck](decks/A2_the_problem.pdf) |
| A3 | Will people act, not just care? (Value) | Landing page + 6 TikTok reels, 3 days | 3,067 views → 26 visits → 13 sign-ups (0 from TikTok); 500 visitors needed | Inconclusive → test again | [A3 deck](decks/A3_testing_what_matters.pdf), [folder](../discovery/a3-landing-page/) |
| A4 | Will they grant inbox access? (Value × Ethics) | "Connect" concept form, QR on campus + messaging | 10 of 17 eligible = 59% (CI 36–78%); n ≥ 30 needed | Path B (de-risk); inconclusive | [A4 deck](decks/A4_discovery_decision_gate.pdf), [folder](../discovery/a4-concept-test/) |
| A5 | Will they actually tap Allow? | Figma Make prototype, 1-to-1 silent sessions | 10 of 16 = 63% (CI 39–82%) vs 30% bar | Success: Value and Ethics 2 → 3 | [A5 deck](decks/A5_build_to_learn.pdf), [folder](../discovery/a5-consent-prototype/) |
| A6 | Can the system deliver? (Feasibility) | This pipeline on 738 hand-labelled emails, 3 inboxes; pricing screen (n = 15) | Recall 95% dev, 47% and 92% on unseen inboxes; service name right 39% | Path B: de-risk the model side | [A6 deck](decks/A6_decide.pdf), [results](../results/a6/), [code](../pipeline.py) |
| A7 | Is it ready for the next step? | Frozen pipeline (tag `a7-frozen`) on 2 never-seen inboxes + privacy leak audit | Held-out pooled: 38/40 alerts fully right = 95% (CI 83–99%), recall 93%; rules alone precision 5%; 2 of 2 privacy audits clean | Success: ready for a limited pilot (25 → 50 users, 4-week retention bar 11%) | [A7 deck](decks/A7_decision_review.pdf), [results](../results/a7/) |

**What changed in our thinking:** from "do they care?" (A2) to "will they act?" (A3) to "will they trust us
with their inbox?" (A4–A5) to "can the system get it right?" (A6–A7).
