# Error analysis — labelled run

Labelled emails: 320

## Service name

- strict (exact labelled name): 51/132 = 39% (95% CI 31%–47%)
- right product: 124/132 = 94% (95% CI 88%–97%)

| Error category | Count | Examples (predicted → correct) |
|---|---|---|
| A. right product, different wording (prefix, plan, version) | 73 | Apple iCloud+ → iCloud+ ×18; Spotify Premium → Spotify ×14; ChatGPT Plus → ChatGPT ×11; Amazon Prime → Prime ×9 |
| B. wrong name although the product WAS in the email (e.g. store / payment channel) | 5 | Apple → Goodnotes ×2; App Store → Duolingo ×1; Google Play → YouTube ×1; PayPal → Netflix ×1 |
| C. only the merchant or operator is named (product NOT in the email) | 3 | Apple → iCloud+ ×2; Google → Google One ×1 |

## Detection

- recall: 132/143 = 92% (95% CI 87%–96%)
- precision: 132/167 = 79% (95% CI 72%–85%)
- false alarms: 35 — of which 6 in personal email threads (replies/forwards), 29 marketing or other
- missed: 11 — of which 4 dropped by the keyword filter (never reached the model)

## Price and charge date

- Price correct: 109/112 = 97% (95% CI 92%–99%)
- Charge date correct: 127/130 = 98% (95% CI 93%–99%)