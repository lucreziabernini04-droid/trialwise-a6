# Error analysis — labelled run

Labelled emails: 393

## Service name

- strict (exact labelled name): 30/31 = 97% (95% CI 84%–99%)
- right product: 30/31 = 97% (95% CI 84%–99%)

| Error category | Count | Examples (predicted → correct) |
|---|---|---|
| C. only the merchant or operator is named (product NOT in the email) | 1 | F.C. [NAME] → FC København ×1 |

## Detection

- recall: 31/34 = 91% (95% CI 77%–97%)
- precision: 31/41 = 76% (95% CI 61%–86%)
- false alarms: 10 — of which 0 in personal email threads (replies/forwards), 10 marketing or other
- missed: 3 — of which 1 dropped by the keyword filter (never reached the model)

## Price and charge date

- Price correct: 12/12 = 100% (95% CI 76%–100%)
- Charge date correct: 11/11 = 100% (95% CI 74%–100%)
