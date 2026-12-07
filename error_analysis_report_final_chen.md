# Error analysis — re-run scored against results_a6.csv

Labelled emails: 320

## Service name

- strict (exact labelled name): 114/132 = 86% (95% CI 79%–91%)
- right product: 128/132 = 97% (95% CI 92%–99%)

| Error category | Count | Examples (predicted → correct) |
|---|---|---|
| A. right product, different wording (prefix, plan, version) | 14 | iCloud → iCloud+ ×5; ChatGPT Plus → ChatGPT ×4; Amazon Prime → Prime ×3; Spotify Premium → Spotify ×2 |
| B. wrong name although the product WAS in the email (e.g. store / payment channel) | 1 | (empty) → Goodnotes ×1 |
| C. only the merchant or operator is named (product NOT in the email) | 3 | (empty) → iCloud+ ×2; (empty) → Google One ×1 |

2 correctly found emails have no reference name (not judged before, or no name in quotes in the note): they are left out.

## Detection

- recall: 134/143 = 94% (95% CI 88%–97%)
- precision: 134/150 = 89% (95% CI 83%–93%)
- false alarms: 16 — of which 1 in personal email threads (replies/forwards), 15 marketing or other
- missed: 9 — of which 2 dropped by the keyword filter (never reached the model)

## Price and charge date

- Price same as the verified value: 108/109 = 99% (95% CI 95%–100%)
  - 1 changed since the labelled run: check them in the app
- Charge date same as the verified value: 96/127 = 76% (95% CI 67%–82%)
  - 31 changed since the labelled run: check them in the app