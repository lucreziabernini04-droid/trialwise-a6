# Trialwise – A6 feasibility prototype

A script that finds free trials and subscriptions in a Gmail export, and a small local app to look at the
results. It is a build-to-learn prototype: it runs on your laptop, there is no server and no Google login.

**Never share** your `.env` (it holds your API key) or any file the scripts create (`results.csv`,
`labels.csv`, `sent_preview.jsonl`, `run_log.json`, the `.mbox` export): they come from your emails.
For the group, only share the numbers from `feasibility_summary.json`.

## 1. Export your emails from Gmail (start this first, it can take a while)

1. In Gmail on a computer, paste a search **with the words in every language your emails come in**
   (English + your own language + the language of the country you live in). Start from English and
   add the line(s) for your languages inside the brackets:
   ```
   (trial OR "free trial" OR subscription OR renewal OR membership OR billing  ...your languages here... ) newer_than:2y
   ```
   | Language | Words to add |
   |---|---|
   | Italian | `OR abbonamento OR "prova gratuita" OR "periodo di prova" OR rinnovo` |
   | French | `OR abonnement OR essai OR "essai gratuit" OR renouvellement` |
   | German | `OR Abo OR Abonnement OR Probeabo OR Testzeitraum OR "kostenlos testen" OR Verlängerung` |
   | Spanish | `OR suscripción OR "prueba gratuita" OR "periodo de prueba" OR renovación` |
   | Portuguese | `OR assinatura OR "teste grátis" OR "avaliação gratuita" OR renovação` |
   | Dutch | `OR abonnement OR proefperiode OR verlenging` |
   | Swedish | `OR prenumeration OR abonnemang OR provperiod OR förnyelse` |
   | Danish / Norwegian | `OR abonnement OR prøveperiode OR fornyelse` |
   | Polish | `OR subskrypcja OR abonament OR "okres próbny" OR odnowienie` |
   | Czech | `OR předplatné OR "zkušební verze" OR obnovení` |
   | Romanian | `OR abonament OR "probă gratuită" OR reînnoire` |
   | Albanian | `OR abonim OR "provë falas" OR rinovim` |
   | Russian / Ukrainian | `OR подписка OR "пробный период" OR продление` |
   | Chinese | `OR 试用 OR 订阅 OR 续订 OR 续费` |

   Example for someone in Switzerland whose emails are in English, German and Swedish:
   ```
   (trial OR "free trial" OR subscription OR renewal OR membership OR billing OR Abo OR Abonnement OR Probeabo OR Testzeitraum OR "kostenlos testen" OR Verlängerung OR prenumeration OR abonnemang OR provperiod OR förnyelse) newer_than:2y
   ```
   Your language is missing? Add the usual words for "subscription", "free trial" and "renewal".
2. Sort by **Most recent** (top right), tick the select-all box, click **"Select all conversations
   that match this search"**, then **Label → Create new → `trialwise`**.
3. Add ~30 "tricky" emails to the same label: order confirmations, shipping notices, a few random
   newsletters. Skip private conversations, bank or health emails.
4. Go to takeout.google.com → **Deselect all** → tick **Mail** → "All Mail data included" → only
   `trialwise` → export. You get a `.mbox` file by email.

## 2. Groq account (free)

1. Sign up at console.groq.com → **API Keys → Create API Key** (set an expiry, e.g. 90 days). Copy it.
2. **Settings → Data Controls → turn on Global ZDR** (zero data retention).

## 3. Set up the folder (Mac)

Put the 4 files (`privacy.py`, `pipeline.py`, `app.py`, `requirements.txt`) and your `.mbox` export in
one folder, e.g. `~/Desktop/trialwise`. In Terminal:

```bash
cd ~/Desktop/trialwise
conda deactivate            # only if you see "(base)" at the start of the line
python3 -m venv .venv
source .venv/bin/activate   # the line must now start with "(.venv)"
python -m pip install -r requirements.txt
nano .env
```

In `nano` write these two lines (your key, then your first and last name, which are removed everywhere):

```
GROQ_API_KEY=gsk_your_key
MY_NAMES=Firstname,Lastname
```

The script has its own keyword filter, which already covers the languages in the table above. If your
emails are in **another language**, add one more line with the words you used in the Gmail search:

```
EXTRA_KEYWORDS=word1,word2,word3
```

Do this **before** running the pipeline: adding your language up front is fine, but don't add words later
because of emails the model missed (that would make the test unfair).

Save with **control + O**, Enter, then **control + X** (control, not cmd).

Every new Terminal window: `cd ~/Desktop/trialwise` and `source .venv/bin/activate`.

## 4. Check what would be sent (sends nothing)

```bash
python pipeline.py your_export.mbox --dry-run
open -e sent_preview.jsonl
```

`sent_preview.jsonl` is exactly what would go to Groq after cleaning. Search it (cmd + F) for your
name, your street and postcode, your phone number, friends' names. Quick checks:

```bash
grep -oE '"subject": "[^"]*"' sent_preview.jsonl | sort | uniq | less    # q to quit
grep -oE "[0-9]{4}" sent_preview.jsonl | sort | uniq -c | sort -rn | head -20
```

Numbers left should be years or prices. If something personal is still there, you have three options
(then run the dry run again and re-check):

- **a name** (yours, a friend's, a family member's): add it to `MY_NAMES` in `.env`, comma separated;
- **a sender you'd rather not send at all** (e.g. health, bank, a work tool with colleagues' names):
  add a line `EXCLUDE_DOMAINS=example.com` to `.env` (comma separated; subdomains included);
- **anything else** (a kind of number, an address format...): tell Lucrezia the *type* of data, without
  pasting it, and she'll add a rule.

**Test-set rule:** do not change the prompt or the rules because of what you see in your emails,
otherwise the test is not fair. Privacy fixes are fine.

## 5. Run it

```bash
python pipeline.py your_export.mbox --limit 5    # quick test
python pipeline.py your_export.mbox              # everything, ~25-30 min
```

If it stops ("Daily limit reached") or you press control + C, run the same command later: emails
already done are skipped.

## 6. Open the app and label

```bash
streamlit run app.py --server.address localhost
```

(`localhost` keeps it visible only on your laptop, important on eduroam.) Stop it with control + C.

Tab **Feasibility check**:

1. For **every** row set **"Truly a subscription?"** to `yes` (a trial/subscription you really had:
   started, ending, renewing, charged, cancelled, price change) or `no` (ads, newsletters, other).
   Decide without looking at "model says".
2. **Only** for rows where you said `yes` **and** "model says" is ticked: set service / price / date to
   `ok`, `wrong`, or `n/a` (the email does not contain it). Write the error type in *note*.
3. Click **Save labels** often. When done, enter Groq's prices (groq.com/pricing) and click
   **Export summary** → share the numbers in `feasibility_summary.json` with the group.

The **Pricing test** tab is for the viability sessions: set the participant code (never a name) in the
sidebar and check that the green "recorded" message appears after each choice.
