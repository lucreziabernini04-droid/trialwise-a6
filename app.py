"""
app.py - Trialwise mini prototype (build-to-learn, runs only on this computer).

Start it with:   streamlit run app.py
It reads results.csv (written by pipeline.py). It contains no email text, only extracted fields.

Tabs:
  1. Upcoming charges - trials/subscriptions with a future charge date, cancel/keep,
     and "did you know about this?" (logged to pilot_log.csv: our Value evidence)
  2. All detections   - everything the model found, to check it against reality
  3. Pricing test     - pricing screen for the viability test (logged to pricing_log.csv)
  4. Feasibility check - you mark the TRUE answer for each email (labels.csv) and the app
                        computes precision, recall, field accuracy and cost per user
"""

import csv
import json
import os
from datetime import date, datetime

import pandas as pd
import streamlit as st

from names import service_key

st.set_page_config(page_title="Trialwise", page_icon="⏰", layout="centered")


def append_row(path, row):
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)


@st.cache_data
def load_results(path):
    df = pd.read_csv(path, dtype={"id": str})
    df["charge_date"] = pd.to_datetime(df["charge_date"], errors="coerce").dt.date
    for col in ["passed_filter", "is_subscription_related", "is_trial"]:
        df[col] = df[col].astype(str).str.lower().eq("true")
    return df


# ---------- sidebar ----------
st.sidebar.header("Settings")
results_path = st.sidebar.text_input("Results file", "results.csv")
today = st.sidebar.date_input("Today", date.today())
participant = st.sidebar.text_input("Participant code (pilot / pricing test)", "P01",
                                    help="A code, never a name.")

st.title("⏰ Trialwise")
st.caption("Prototype for learning - runs locally, no data leaves this computer from the app.")
if os.path.exists("DEMO_MODE"):
    st.info("DEMO DATA: fictional services and emails, created for this demo. These are not our test results.")

if not os.path.exists(results_path):
    st.info("No results yet. Run `python pipeline.py your_file.mbox` first.")
    df = None
else:
    df = load_results(results_path)

tab1, tab2, tab3, tab4 = st.tabs(["Upcoming charges", "All detections", "Pricing test", "Feasibility check"])

# ---------- tab 1: upcoming charges ----------
with tab1:
    if df is not None:
        found = df[df["is_subscription_related"]]
        upcoming = found[found["charge_date"].notna() & (found["charge_date"] >= today)]
        # one card per service: keep the nearest date ("iCloud" and "Apple iCloud+" are one service)
        upcoming = upcoming.assign(_key=upcoming["service"].map(service_key))
        upcoming["_key"] = upcoming["_key"].where(upcoming["_key"] != "", upcoming["sender_domain"])
        upcoming = upcoming.sort_values("charge_date").drop_duplicates("_key", keep="first")

        c1, c2, c3 = st.columns(3)
        c1.metric("Emails scanned", len(df))
        c2.metric("Subscription emails", len(found))
        c3.metric("Upcoming charges", len(upcoming))

        if upcoming.empty:
            st.success("No upcoming charges found.")
        for _, r in upcoming.iterrows():
            days = (r["charge_date"] - today).days
            price = f"{r['price']:.2f} {r['currency'] or ''}".strip() if pd.notna(r["price"]) else "price unknown"
            label = "FREE TRIAL" if r["is_trial"] else "SUBSCRIPTION"
            with st.container(border=True):
                st.markdown(f"**{r['service'] or r['sender_domain']}** · {label}")
                st.markdown(
                    f"{'⚠️ ' if days <= 3 else ''}Charges **{price}** in **{days} days** "
                    f"({r['charge_date']:%d %b %Y}) · {r['billing_period']}"
                )
                k = r["id"]
                a, b, c, d = st.columns(4)
                choice = None
                if a.button("Cancel", key=f"cancel{k}"):
                    choice = "cancel"
                if b.button("Keep", key=f"keep{k}"):
                    choice = "keep"
                if c.button("I knew", key=f"knew{k}"):
                    choice = "knew"
                if d.button("I'd forgotten", key=f"forgot{k}"):
                    choice = "forgotten"
                if choice:
                    append_row("pilot_log.csv", {
                        "time": datetime.now().isoformat(timespec="seconds"),
                        "participant": participant, "item_id": k,
                        "service": r["service"], "days_to_charge": days, "answer": choice,
                    })
                    st.toast(f"Saved: {choice}")

# ---------- tab 2: all detections ----------
with tab2:
    if df is not None:
        only_found = st.checkbox("Only subscription-related", value=True)
        view = df[df["is_subscription_related"]] if only_found else df
        st.dataframe(
            view[["email_date", "sender_domain", "service", "event_type", "is_trial",
                  "price", "currency", "billing_period", "charge_date", "confidence"]],
            hide_index=True, width="stretch",
        )
        st.caption("Use this to check the model: is each row right? Did it miss anything you know about?")

# ---------- tab 3: pricing test ----------
with tab3:
    st.subheader("Keep Trialwise watching your trials?")
    st.write("Pick the option you would choose today.")
    with st.expander("Facilitator settings (hide during the test)"):
        p1 = st.text_input("Option 1", "Free - 1 subscription tracked")
        p2 = st.text_input("Option 2", "CHF 1.90 / month - unlimited")
        p3 = st.text_input("Option 3", "CHF 14.90 / year - unlimited")
        knows = st.radio("Participant knows the facilitator?",
                         ["stranger", "acquaintance", "friend"], horizontal=True)
    reason = st.text_input("Why? (optional)")
    cols = st.columns(4)
    for col, option in zip(cols, [p1, p2, p3, "No thanks"]):
        if col.button(option, key=f"price_{option}", width="stretch"):
            append_row("pricing_log.csv", {
                "time": datetime.now().isoformat(timespec="seconds"),
                "participant": participant, "knows_facilitator": knows,
                "choice": option, "reason": reason,
            })
            st.success("Thank you! Your choice was recorded.")

# ---------- tab 4: feasibility check ----------
LABELS = "labels.csv"
FIELD_CHOICES = ["", "ok", "wrong", "n/a"]


def pct(a, b):
    return f"{a / b:.0%}" if b else "–"


with tab4:
    st.subheader("Is the model right?")
    st.write(
        "For each email, set **Truly a subscription?** to *yes* if it is about a trial or subscription "
        "you actually had (started, ending, renewing, charged, cancelled, price change), *no* otherwise "
        "(ads, newsletters, receipts for one-off purchases...). Decide without looking at what the model said. "
        "Then, for the *yes* rows the model also found, mark whether service, price and date are right. "
        "If the subject is not enough, look the email up in Gmail."
    )
    if df is None:
        st.info("Run the pipeline first.")
    else:
        base = df[["id", "email_date", "sender_domain", "subject_clean", "passed_filter",
                   "is_subscription_related", "service", "price", "currency", "charge_date"]].copy()
        base["analysed"] = df["event_type"].notna() & (df["event_type"].astype(str) != "")
        base = base.rename(columns={"is_subscription_related": "model_says"})
        if os.path.exists(LABELS):
            old = pd.read_csv(LABELS, dtype=str, keep_default_na=False).fillna("")  # keep "n/a" labels as text
            base = base.merge(old, on="id", how="left")
        for col, default in [("truth", "?"), ("service_ok", ""), ("price_ok", ""), ("date_ok", ""), ("note", "")]:
            if col not in base:
                base[col] = default
            base[col] = base[col].fillna(default).replace("", default)

        only_open = st.checkbox("Show only emails still to label", value=False)
        view = base[base["truth"] == "?"] if only_open else base
        edited = st.data_editor(
            view,
            key="labels_editor",
            hide_index=True,
            height=420,
            disabled=["id", "email_date", "sender_domain", "subject_clean", "passed_filter",
                      "model_says", "service", "price", "currency", "charge_date", "analysed"],
            column_order=["truth", "email_date", "sender_domain", "subject_clean", "model_says",
                          "service", "price", "currency", "charge_date", "service_ok", "price_ok",
                          "date_ok", "note"],
            column_config={
                "truth": st.column_config.SelectboxColumn("Truly a subscription?", options=["?", "yes", "no"]),
                "subject_clean": st.column_config.TextColumn("subject", width="medium"),
                "model_says": st.column_config.CheckboxColumn("model says"),
                "service_ok": st.column_config.SelectboxColumn("service ok?", options=FIELD_CHOICES),
                "price_ok": st.column_config.SelectboxColumn("price ok?", options=FIELD_CHOICES),
                "date_ok": st.column_config.SelectboxColumn("date ok?", options=FIELD_CHOICES),
                "note": st.column_config.TextColumn("note (error type)"),
            },
        )
        if st.button("💾 Save labels", type="primary"):
            merged = base.set_index("id")
            merged.update(edited.set_index("id")[["truth", "service_ok", "price_ok", "date_ok", "note"]])
            merged.reset_index()[["id", "truth", "service_ok", "price_ok", "date_ok", "note"]].to_csv(LABELS, index=False)
            st.success(f"Saved in {LABELS}.")
            base = merged.reset_index()

        # ----- metrics -----
        lab = base[base["truth"].isin(["yes", "no"])].copy()
        not_analysed = lab[lab["passed_filter"] & ~lab["analysed"]]
        lab = lab[~(lab["passed_filter"] & ~lab["analysed"])]
        truth = lab["truth"].eq("yes")
        pred = lab["model_says"].fillna(False).astype(bool) & lab["passed_filter"]
        tp, fp = int((truth & pred).sum()), int((~truth & pred).sum())
        fn, tn = int((truth & ~pred).sum()), int((~truth & ~pred).sum())
        missed_by_filter = int((truth & ~lab["passed_filter"]).sum())

        st.divider()
        st.markdown(f"**Labelled {len(base[base['truth'] != '?'])} of {len(base)} emails**")
        if len(not_analysed):
            st.warning(f"{len(not_analysed)} labelled emails passed the filter but were not analysed yet: "
                       "they are left out. Run the pipeline again to include them.")
        m1, m2, m3 = st.columns(3)
        m1.metric("Recall", pct(tp, tp + fn), help="Of the real subscription emails, how many the system found.")
        m2.metric("Precision", pct(tp, tp + fp), help="Of what the system flagged, how much was right.")
        f1 = 2 * tp / (2 * tp + fp + fn) if (tp + fp + fn) else None
        m3.metric("F1", f"{f1:.2f}" if f1 is not None else "–")
        st.caption(f"Found correctly {tp} · false alarms {fp} · missed {fn} "
                   f"(of which {missed_by_filter} dropped by the keyword filter) · correctly ignored {tn}")

        tp_rows = lab[truth & pred]
        fields = {}
        cols = st.columns(3)
        for col, (name, label) in zip(cols, [("service_ok", "Service"), ("price_ok", "Price"), ("date_ok", "Date")]):
            judged = tp_rows[tp_rows[name].isin(["ok", "wrong"])]
            ok = int(judged[name].eq("ok").sum())
            fields[name] = {"ok": ok, "judged": len(judged)}
            col.metric(f"{label} correct", pct(ok, len(judged)), help=f"Out of {len(judged)} found emails you checked.")

        # ----- cost per user -----
        st.markdown("**Cost estimate**")
        c1, c2 = st.columns(2)
        price_in = c1.number_input("USD per 1M input tokens", value=0.15, step=0.01, format="%.2f",
                                   help="Check the current price for your model on groq.com/pricing")
        price_out = c2.number_input("USD per 1M output tokens", value=0.75, step=0.01, format="%.2f")
        cost = None
        if os.path.exists("run_log.json"):
            log = json.load(open("run_log.json"))
            u = log.get("usage", {})
            if u.get("calls"):
                per_email = (u["prompt_tokens"] * price_in + u["completion_tokens"] * price_out) / 1e6 / u["calls"]
                dates = pd.to_datetime(df.loc[df["passed_filter"], "email_date"], errors="coerce").dropna()
                months = max(1.0, (dates.max() - dates.min()).days / 30.4) if len(dates) else 1.0
                per_month = df["passed_filter"].sum() / months
                cost = {"usd_per_email": per_email, "emails_per_month": per_month,
                        "usd_per_user_month": per_email * per_month}
                st.write(f"≈ **{per_email * 1000:.3f} USD per 1,000 emails** · this inbox sends "
                         f"≈ {per_month:.1f} emails/month to the model → "
                         f"≈ **{cost['usd_per_user_month']:.4f} USD per user per month**")
                st.caption("Based on the tokens of the last pipeline run (run_log.json).")
        else:
            st.caption("No run_log.json yet.")

        if st.button("Export summary for the slides"):
            summary = {"labelled": int(len(lab)), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                       "missed_by_filter": missed_by_filter,
                       "recall": tp / (tp + fn) if tp + fn else None,
                       "precision": tp / (tp + fp) if tp + fp else None,
                       "f1": f1, "fields": fields, "cost": cost,
                       "exported_at": datetime.now().isoformat(timespec="seconds")}
            with open("feasibility_summary.json", "w") as f:
                json.dump(summary, f, indent=2)
            st.success("Saved in feasibility_summary.json")
