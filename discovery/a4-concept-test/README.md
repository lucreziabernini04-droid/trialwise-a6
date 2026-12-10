# A4 · "Connect" concept test (Value × Ethics)

Full slides: [A4 deck](../../docs/decks/A4_discovery_decision_gate.pdf), appendix A6–A7.

**Why this test.** A3 measured a free email sign-up, which costs nothing. Trialwise only works if people
grant inbox access, so A4 tested Value at its real cost: trust. Decision: Path B (de-risk).

**Hypothesis (H1 + H2).** People who track free trials by hand will grant Trialwise read-only inbox access
if privacy is clear.

**Artifact.** A one-page Netlify form: https://trialwise-test.netlify.app/?ch=test
(the `test` link is the one to open it: each sharing channel had its own `?ch=` link, and `test` does not
count as a real channel). Shared in person with the QR code below and through messaging links. The deck shows
the address as `trialwiseapp.netlify.app` (now offline); the live copy of the same form is the one above.
The page states the concept before the question, says it is an EPFL CS-500 student project, and collects
no inbox, password or permission.

<img src="qr_code.png" alt="QR code used on campus" width="180">

**Criteria, frozen before the test.** Minimum 30 eligible responses. Success if the 95% Wilson interval of
"Connect" is above 30%; failure if it is below.

**Result.**

| Measure | Value |
| --- | --- |
| Form submissions | 39 |
| Eligible (≥ 1 free trial, tracks trials by hand) | 17 |
| Chose "Connect" | 10 of 17 = 59% (95% CI 36–78%) |
| Verdict | **Inconclusive** (n = 17 < 30) |
| Had an unwanted charge before | 25 of 39 |
| Top reason for "Not now" | Privacy (7 of 14) |

Limits: a stated choice, not observed behaviour; the channel field had the same value in every row, so the
source is not reliable. Next learning goal: will people really connect their inbox at a permission step? → A5.

Raw responses are not published (they include optional email addresses); only the counts above.
