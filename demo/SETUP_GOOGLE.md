# Demo setup: Google sign-in (about 15 minutes, once)

The demo uses **Option A**: our own app + the Gmail API in *testing mode*.

**Demo fence.** We use Era's account (eruce.aliu03@gmail.com), so the app is fenced to the
synthetic emails: they are inserted only under a label `trialwise-demo` (not the inbox), the app
only queries that label, and it re-checks every message's label before using it. Real emails in
the account are never fetched, sent to the model or shown. The app doesn't display the account
address; Google's own sign-in screen does, so sign in before the audience is watching.
(A separate demo account would be cleaner; the fence keeps the same guarantee for the screen.)

## 1. Account
Google Cloud requires **2-Step Verification** on the account that creates the project
(myaccount.google.com/signinoptions/twosv).

## 2. Create the Google Cloud project (use YOUR normal Google account or the demo one)
1. Go to **console.cloud.google.com** → project picker (top left) → **New project** → name `Trialwise Demo` → Create.
2. Menu → **APIs & Services → Library** → search **Gmail API** → **Enable**.

## 3. OAuth consent screen + client
1. Menu → **Google Auth Platform** (older UI: *APIs & Services → OAuth consent screen*) → **Get started**.
   - App name: `Trialwise (demo)` · Support email: yours · Audience: **External** · Contact email: yours → Create.
2. **Audience → Test users → Add users** → add the demo account (and your own, for testing). Leave the app in **Testing**.
3. **Data access → Add or remove scopes** → tick
   - `.../auth/gmail.readonly` (the app: read only)
   - `.../auth/gmail.insert` and `.../auth/gmail.labels` (only used once, to create the label
     and load the synthetic emails; the permission is dropped right after) → Save.
4. **Clients → Create client** → Application type **Desktop app** → name `Trialwise demo laptop` → Create →
   **Download JSON**. Rename the file to `credentials.json` and put it in `trialwise/demo/`.
   Never commit it (it is in .gitignore).

## 4. Fill the demo inbox (once)
Double-click `demo/run_demo.command` once to install the Google libraries, or in Terminal:
```
cd ~/Desktop/trialwise && source .venv/bin/activate
pip install -r demo/requirements-demo.txt
python demo/make_demo.py
python demo/gmail_reader.py load-demo
```
Sign in with the demo account. Google shows *"Google hasn't verified this app"*: click
**Advanced → Go to Trialwise (demo) (unsafe)** → allow. 10 synthetic emails appear under the
`trialwise-demo` label (left sidebar in Gmail), not in the inbox.

## 5. Run the demo
Double-click `demo/run_demo.command` (or `streamlit run demo/demo_app.py --server.address localhost`).
Click **Connect Gmail**, sign in as the demo account, then **Scan**.

## Before Demo Day (important)
- In testing mode Google sign-ins **expire after 7 days**. On the morning of Thu 17 Dec, click
  *Disconnect* in the app and connect again (or delete `demo/token_read.json`).
- Do one live scan with internet before the session: it saves `cache_results.json`, so the
  sidebar option *"No internet: show last saved results"* works if the wifi dies.
- Third fallback: *Offline backup (demo.mbox)* in the sidebar needs no Google sign-in at all
  (it still needs internet for the model, unless you also tick *No internet*).
- Say it on stage: the warning screen is because the app is in Google's testing mode;
  verification (and the CASA security review for Gmail scopes) is on the roadmap.
