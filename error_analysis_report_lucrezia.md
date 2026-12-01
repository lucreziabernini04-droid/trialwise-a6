# Error analysis — labelled run

Labelled emails: 242

## Service name

- strict (exact labelled name): 43/106 = 41% (95% CI 32%–50%)
- right product: 103/106 = 97% (95% CI 92%–99%)

| Error category | Count | Examples (predicted → correct) |
|---|---|---|
| A. right product, different wording (prefix, plan, version) | 60 | Apple iCloud+ → iCloud+ ×26; iCloud → iCloud+ ×25; Claude → Claude Pro ×4; ATM → ATM Milano ×1 |
| B. wrong name although the product WAS in the email (e.g. store / payment channel) | 1 | Apple → Goodnotes ×1 |
| C. only the merchant or operator is named (product NOT in the email) | 2 | IGPDecaux → BikeMi ×1; IGPDecaux S.p.A. → BikeMi ×1 |

## Detection

- recall: 106/111 = 95% (95% CI 90%–98%)
- precision: 106/130 = 82% (95% CI 74%–87%)
- false alarms: 24 — of which 14 in personal email threads (replies/forwards), 10 marketing or other
- missed: 5 — of which 3 dropped by the keyword filter (never reached the model)

## Price and charge date

- Price correct: 82/85 = 96% (95% CI 90%–99%)
- Charge date correct: 98/100 = 98% (95% CI 93%–99%)
