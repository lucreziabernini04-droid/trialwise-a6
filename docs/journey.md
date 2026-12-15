# Trialwise: decisions, criteria and evidence (A1 → A7)

Trialwise finds free trials and subscriptions in a user's billing emails and warns before the charge,
while cancelling is still possible. This page links every decision to the evidence behind it.
All numbers come from the presentations we submitted, in [`decks/`](decks/).

**Course logic we followed:** test the assumption that would end the product if it were wrong, and move
from cheap evidence to costly evidence only when the result justified it.
Each test had its success, failure and inconclusive criteria set before it ran; from A4 on, success
means the 95% Wilson interval lies entirely above the bar. The criteria and the sources behind them are
in [Decision criteria](#decision-criteria-and-their-sources), below the table.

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

## Decision criteria and their sources

### A3 · Landing page

- **Metric:** visitor-to-sign-up rate (early-access sign-ups ÷ unique landing-page visitors).
- **Rule:** success ≥ 2% · failure ≤ 0.5% · inconclusive under 500 visitors, or between 0.5% and 2%.
- **Why these bars:** 2% sits just below the cross-industry median conversion rate of about 2.35%
  (WordStream, 2014) and well below the median for SaaS landing pages, 3.8% (Unbounce, 2024): a modest
  bar for cold, organic social traffic. About a quarter of accounts convert below 1% (WordStream, 2014),
  so 0.5% is the bottom tier. At 500 visitors the two bars can be told apart: 10 sign-ups (2%) give a
  95% Wilson interval of 1.1–3.6%, 2 sign-ups (0.4%) one of 0.1–1.5%.

### A4 · "Connect my inbox" form

- **Metric:** share of eligible people who choose "Connect my inbox".
- **Rule:** at least 30 eligible responses · success if the 95% Wilson interval is above 30% (at n = 30,
  14 or more) · failure if it is below 30% · inconclusive otherwise.
- **Why 30%:** close to the median opt-in for a comparable privacy-sensitive permission, Apple's App
  Tracking Transparency prompt: 29% per app in AppsFlyer's data (Rosenfelder, 2021).

### A5 · Consent prototype

- **Metric:** Allow rate = Allow ÷ eligible people who pressed a button.
- **Rule:** minimum n = 15 · success ≥ 8 Allow · failure ≤ 1 · inconclusive 2–7 (95% Wilson interval
  against 30%).
- **Why 30%:** the same benchmark as A4, 29% for Apple's tracking prompt (Rosenfelder, 2021). For scale,
  push notifications reach 67% opt-in and location 7.7% (Airship, 2019).

### A6 · Evidence review

- **Rule:** five checks on every piece of evidence: relevant, credible, sufficient, consistent, safe.
- **Why:** the course's decision framework (Kaboli & Zamir, 2026). A6 also set the A7 criteria below.

### A7 · Held-out test

- **Metric:** alerts with service, price and charge date all correct, pooled over the two held-out inboxes.
- **Rule:** success if the 95% Wilson lower bound is above 70% **and** pooled recall ≥ 80% · failure if
  the upper bound is below 70% · inconclusive otherwise. **Guardrail:** any personal item sent to the
  model overrides success.
- **Why 70%:** below about 70% reliability, people using an alerting aid do worse than people with no
  aid at all (Wickens & Dixon, 2007). A strong model gets about 85% of each receipt field right
  (Braintrust Team, 2026), so three fields together land between about 61% and 85%.
- **Why 80% recall:** a missed alert is a charge the user pays; with miss-prone alerts people stop
  relying on them (Dixon & Wickens, 2006), while alerting aids still helped above 80% reliability
  (Xu, Wickens & Rantanen, 2007).
- Full text and definitions: [CRITERIA.md](../CRITERIA.md).

### Pilot · Adoption

- **Metric:** 4-week retention: still connected, and opened the app or an alert at least once in week 4.
- **Rule:** success if the 95% Wilson lower bound is above 11% · failure if the upper bound is below 11%.
  First look at 25 users (97.5% interval): success at 7 or more; otherwise extend to 50: success at
  10 or more, failure at 1 or fewer.
- **Stop rule:** any personal item sent to the model, or fewer than 70% of user-checked alerts fully
  correct for two weeks in a row.
- **Why 11%:** the midpoint of Day-30 retention for finance apps, from 4.5% (AppsFlyer data; Business of
  Apps, n.d.) to about 17% (Airship, via EMARKETER, n.d.). **Why two stages:** with 25 users alone the
  test could never fail, since even 0 of 25 has an upper bound of 13.3%.

## References

Airship. (2019, May 22). *Airship's data study reveals the state of global mobile permissions one year
into GDPR* [Press release]. https://www.airship.com/newsroom/data-study-gdpr-mobile-permissions/

Airship, via EMARKETER. (n.d.). *Finance apps keep users engaged longer than any other industry*.
https://www.emarketer.com/content/finance-apps-keep-users-engaged-longer-than-any-other-industry

Braintrust Team. (2026, October 2). *How to score individual fields in LLM document extraction*.
https://www.braintrust.dev/articles/how-to-score-individual-fields-in-llm-document-extraction

Business of Apps. (n.d.). *Finance app benchmarks: retention rate* (AppsFlyer data, 2020–2023).
https://www.businessofapps.com/?p=98027

Dixon, S. R., & Wickens, C. D. (2006). Automation reliability in unmanned aerial vehicle control: A
reliance-compliance model of automation dependence in high workload. *Human Factors, 48*(3), 474–486.

Kaboli, A., & Zamir, A. (2026). *AI product management (CS-500)* [Lecture slides]. EPFL.

Rosenfelder, S. (2021, April 8). *Initial data indicates ATT opt-in rates are much higher than
anticipated*. AppsFlyer.

Unbounce. (2024). *Conversion benchmark report*. https://unbounce.com/conversion-benchmark-report/

Wickens, C. D., & Dixon, S. R. (2007). The benefits of imperfect diagnostic automation: A synthesis of
the literature. *Theoretical Issues in Ergonomics Science, 8*(3), 201–212.

WordStream. (2014, March 17). *What's a good conversion rate? (It's higher than you think)*.
https://www.wordstream.com/blog/ws/2014/03/17/what-is-a-good-conversion-rate

Xu, X., Wickens, C. D., & Rantanen, E. M. (2007). Effects of conflict alerting system reliability and
task difficulty on pilots' conflict detection with cockpit display of traffic information.
*Ergonomics, 50*(1), 112–130.
