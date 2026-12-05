# demo/ — Trialwise live MVP (Era, A7)

The app is not only a front end: the **frozen pipeline is its engine**.

```
Gmail sign-in (read-only) → gmail_reader.py: fetch billing-like emails      ← new
→ prefilter.py → privacy.py → pipeline.analyse_emails() → names.py        ← frozen (a7-frozen)
→ demo_app.py screens                                                      ← new
```

| File | What it does |
|---|---|
| `demo_app.py` | Streamlit screens: Connect Gmail, Scan, Upcoming charges, correct an unknown service, "I'd forgotten" / "Cancel" log |
| `demo_core.py` | Logic behind the screens (sorting, corrections, log, cache). No extraction: it calls `pipeline.analyse_emails()` and stops with an error if that function is missing |
| `gmail_reader.py` | Read-only Gmail fetch; turns each email into the same dict as `pipeline.read_mbox()` (checked: identical output on demo.mbox) |
| `make_demo.py` | 10 synthetic emails (fictional brands, dates relative to today): 7 subscription events incl. a payment failure and an unknown merchant, 3 tricky ones (2 promos, 1 one-off order) |
| `SETUP_GOOGLE.md` | One-time Google Cloud / OAuth testing-mode setup and Demo Day checklist |
| `run_demo.command` | Double-click launcher (installs, creates demo.mbox, starts the app on localhost:8502) |

**Demo fence:** the reader only queries the `trialwise-demo` label and re-checks each message's
label, and `load-demo` inserts the synthetic emails only under that label, so real emails in the
same account are never fetched or shown.

The sidebar shows the pipeline's git tag (`git describe`), so anyone can check the app ran `a7-frozen`.

**Not committed** (.gitignore): `credentials.json`, `token_*.json`, `cache_results.json`,
`corrections.json`, `actions_log.csv`.

Demo data only: screenshots of this app are development progress, not evidence.
