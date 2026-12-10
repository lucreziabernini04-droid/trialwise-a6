# Held-out test guide

How to run the A7 held-out test: the frozen pipeline on an inbox it has never seen, scored against
the criteria in [CRITERIA.md](CRITERIA.md).

**Why a held-out test.** The pipeline was built and tuned on three dev inboxes. An inbox it has never
seen shows whether the results hold for new users or only for the inboxes we tuned on. That only
works if nothing is changed after the results are seen, hence the rules below.

> **Rules of the test**
> 1. Use **only** the frozen version (tag `a7-frozen`). No `.py` file of the pipeline is edited.
> 2. The Gmail search words are chosen **before** the run (step 1). No words are added later because
>    the model missed an email.
> 3. "Truly a subscription?" is decided **from the email itself**, not from what the model says.
> 4. Privacy fixes are always allowed: `MY_NAMES` and `EXCLUDE_DOMAINS` in `.env` (step 4).
> 5. Never shared: the `.mbox`, `.env`, `results.csv`, `labels.csv`, `sent_preview.jsonl`,
>    `error_analysis.md`, or screenshots of them. Only the counts listed in step 7 leave the laptop.

**Time:** the Gmail export can take a few hours; after that, about 2 hours in total (setup 15 min,
run about 30 min unattended, labelling about 1 hour). The commands below are for macOS.

---

## 1. Export the emails

Follow **section 1 of [docs/running_the_pipeline.md](docs/running_the_pipeline.md)**: a Gmail search with the words for the inbox's
languages, everything labelled `trialwise`, about 30 tricky emails added (orders, shipping,
newsletters), then only that label exported from takeout.google.com. The result is a `.mbox` file.

## 2. Groq account

Follow **section 2 of docs/running_the_pipeline.md**: a free API key, with **Global ZDR** (zero data retention) turned on.

## 3. Get the frozen version

1. On the repository page, open the branch menu (it shows `main`) → **Tags** → **`a7-frozen`**.
2. **Code → Download ZIP**, then unzip it.
3. Create a folder (e.g. `~/Desktop/trialwise`) containing `pipeline.py`, `names.py`, `privacy.py`,
   `prefilter.py`, `error_analysis.py`, `app.py`, `requirements.txt` and the `.mbox` export.
4. Follow **section 3 of docs/running_the_pipeline.md** (create `.venv`, install the requirements, write `.env`).
5. Check the version:
   ```bash
   shasum pipeline.py names.py privacy.py prefilter.py
   ```
   The lines must start with `7cc982a79b`, `a46053a562`, `c4b860c303`, `a1e2c18334`.
   If one differs, the folder does not contain the frozen version: download it again.

## 4. Privacy check (sends nothing)

```bash
python pipeline.py your_export.mbox --dry-run
open -e sent_preview.jsonl
```

Run the checks in **section 4 of docs/running_the_pipeline.md** (own name, address, phone number, other people's names).
Fix anything personal with `MY_NAMES` / `EXCLUDE_DOMAINS` and repeat the dry run until it is clean.

**Record for the redaction audit** (counts only, never the data itself): how many personal items the
first dry run contained, by type (e.g. "2 names, 1 phone number"), and how many were left after the fixes.

## 5. Run

```bash
python pipeline.py your_export.mbox --limit 5    # quick test
python pipeline.py your_export.mbox              # everything, about 30 min
```

Check the version in the log: `run_log.json` must contain `"filter": "prefilter.py sha1:a1e2c18334"`.

If the run stops ("Daily limit reached"), run the same command again later: emails already analysed
are skipped.

## 6. Label

```bash
streamlit run app.py --server.address localhost
```

In the tab **Feasibility check** (details in **section 6 of docs/running_the_pipeline.md**):

1. **Every** row: "Truly a subscription?" → `yes` (a trial or subscription the person really had:
   started, ending, renewing, charged, cancelled, price change) or `no` (ads, newsletters, everything else).
2. Only rows with `yes` **and** "model says" ticked: service / price / date → `ok`, `wrong` or `n/a`.
   - **Service:** `ok` only if it is exactly the right name. Otherwise `wrong`, with the right name
     **in quotes** in *note*, e.g. `"Spotify"`. The scoring then counts "Spotify Premium" for
     "Spotify" as the right product, and "Apple" for "iCloud+" as wrong.
   - **Price / date:** `n/a` only if the email does not contain it **and** the model left it empty.
     A value the email does not support is `wrong`.
3. **Save labels** regularly. When every row is labelled: **Export summary**.

## 7. Score

Download **`a7_metrics.py` from `main`** into the same folder. It is not part of the frozen tag
because it only reads the results and the labels: it computes the A7 metric defined in
[CRITERIA.md](CRITERIA.md) and changes nothing in the pipeline.

```bash
python a7_metrics.py
python error_analysis.py
```

What is shared from each held-out inbox:

- **`a7_metrics.json`** (counts only, no email text, no service names). The held-out inboxes are
  pooled with `python a7_metrics.py --pool inbox1.json inbox2.json`, which gives the decision.
- the false-alarm and missed-email categories from `error_analysis.md` (counts only)
- the redaction audit from step 4 (counts by type)
- the `shasum` output from step 3

`error_analysis.md` names the inbox owner's subscriptions, so it stays on their laptop.
