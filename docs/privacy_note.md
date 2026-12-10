# Privacy note: what leaves the laptop

Trialwise reads billing emails, so privacy was the top reason people declined inbox access in A4 and A5.
This note describes the data flow as the code implements it (see the code at the repository root).

## Data flow

1. **Input stays local.** The pipeline reads a Gmail export (`.mbox`) on the user's laptop. Nothing is uploaded.
2. **Filter.** A keyword filter and [`prefilter.py`](../prefilter.py) skip emails that are not about trials
   or subscriptions. Skipped emails are **never sent anywhere**. Senders in `EXCLUDE_DOMAINS` are never sent.
3. **Redaction.** [`privacy.py`](../privacy.py) replaces links, email addresses, IBAN and account numbers,
   phone numbers, card numbers, numbers with 5+ digits (order, contract, customer IDs), alphanumeric codes,
   names after greetings, the user's own names (`MY_NAMES`) and address lines with placeholders.
   Prices and dates are kept, because they are what the model must read.
4. **Sent to the LLM.** Only the sender domain, the date, the cleaned subject and the first 1,500 characters
   of the cleaned text. Model: `gpt-oss-120b` on Groq, with zero data retention turned on in the account.
   Zero retention is **stated by the provider, not verified by us**.
5. **Output.** The model returns a few fields (event type, service, price, currency, billing period, charge date,
   confidence). `results.csv` stores these fields, the sender domain and the cleaned subject, never the email
   body, on the laptop.

## Controls

- **Dry run** (`--dry-run`): writes `sent_preview.jsonl`, exactly what would be sent, and sends nothing.
  Every inbox owner reads it before the real run.
- **Leak audit (A7):** each owner counts leaks by type in their own preview; 0 high-risk leaks is a guardrail.
- **Nothing personal in the repository:** `.gitignore` blocks `.env`, `.mbox`, `.csv`, `.jsonl` and logs.
  Only aggregated counts are shared in the team and published in [`results/`](../results/).
- **The user decides:** Trialwise detects and reminds; it never cancels or acts on an account.

## Known limits

- Redaction is rule-based (regular expressions) and has not been tested adversarially.
- The demo app with Gmail sign-in uses Google's testing mode; a public launch would need Google verification
  of the restricted Gmail scope.
- A legal review against GDPR and the Swiss FADP has not been done.
