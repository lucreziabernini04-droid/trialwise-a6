"""
demo_app.py - Trialwise live MVP for Demo Day (Era, A7)

    streamlit run demo/demo_app.py --server.address localhost

Flow (demo script, 2-3 min):
  1. Connect Gmail  -> Google sign-in + consent (demo account, read-only)
  2. Scan           -> fetch billing-like emails -> FROZEN PIPELINE analyse_emails()
  3. Upcoming charges: service, price, next charge
  4. Correct an "unknown service"
  5. "I'd forgotten" / "Cancel" -> logged (Trialwise never cancels for you)

Demo data only (synthetic emails on a demo account). Not evidence.
"""
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_core as core  # noqa: E402
import gmail_reader as gr  # noqa: E402

st.set_page_config(page_title="Trialwise", page_icon="⏰", layout="centered")

CUR = {"CHF": "CHF ", "EUR": "€", "USD": "$", "GBP": "£"}
EVENT_LABEL = {
    "trial_started": "Free trial", "trial_ending": "Trial ending", "trial_ended": "Trial ended",
    "subscription_started": "New subscription", "renewal_upcoming": "Renews soon", "charged": "Charged",
    "price_change": "Price change", "cancelled": "Cancelled", "other": "Subscription",
}
PERIOD = {"monthly": "/ month", "yearly": "/ year", "weekly": "/ week"}

ss = st.session_state
ss.setdefault("rows", None)
ss.setdefault("source", None)
ss.setdefault("stats", None)
ss.setdefault("payloads", [])

# ---------- sidebar: mode + transparency ----------
with st.sidebar:
    st.markdown("### Demo settings")
    mode = st.radio("Email source", ["Live Gmail (demo account)", "Offline backup (demo.mbox)"],
                    help="Offline backup uses the same synthetic emails without Google sign-in.")
    use_cache = st.checkbox("No internet: show last saved results", value=False,
                            help="Skips the LLM call and shows the results of the last successful scan.")
    st.divider()
    st.caption(f"Engine: frozen pipeline `{core.pipeline_version()}`")
    st.caption("Read-only Gmail access · PII redacted before the LLM · zero data retention")
    if st.button("Reset demo (corrections + log)"):
        core.reset_demo()
        ss.rows, ss.stats = None, None
        st.rerun()

st.title("⏰ Trialwise")
st.caption("Never pay for a trial you forgot. · Demo data on a demo account")

# ---------- 1. connect ----------
st.subheader("1 · Connect your inbox")
svc = None
if mode.startswith("Live"):
    if gr.signed_in():
        try:
            svc = gr.sign_in()
            c1, c2 = st.columns([3, 1])
            c1.success(f"Connected (read-only) · demo label '{gr.DEMO_LABEL}' only")
            if c2.button("Disconnect"):
                gr.sign_out()
                ss.rows = None
                st.rerun()
        except Exception as e:
            st.error(f"Google sign-in failed: {e}")
    else:
        st.write("Trialwise only reads billing-like emails. It can't send, delete or change anything. "
                 "For this demo it reads only the synthetic emails in the 'trialwise-demo' label.")
        if st.button("🔐 Connect Gmail", type="primary"):
            with st.spinner("Opening Google sign-in in your browser…"):
                try:
                    gr.sign_in()
                    st.rerun()
                except SystemExit as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Google sign-in failed: {e}")
else:
    st.info("Offline backup: the same synthetic emails, read from demo.mbox.")

# ---------- 2. scan ----------
st.subheader("2 · Scan")
ready = (svc is not None) or not mode.startswith("Live") or use_cache
if st.button("🔍 Scan for trials and subscriptions", type="primary", disabled=not ready):
    try:
        if use_cache:
            cached = core.load_cache()
            if not cached:
                st.error("No saved results yet: run one scan with internet first.")
                st.stop()
            ss.rows, ss.source = cached["rows"], f"saved results from {cached['saved_at']}"
            ss.stats = None
        else:
            with st.spinner("Fetching billing-like emails…"):
                if mode.startswith("Live"):
                    bar = st.progress(0.0)
                    emails = gr.fetch_billing_emails(svc, progress=lambda i, n: bar.progress(i / n))
                    bar.empty()
                else:
                    emails = gr.emails_from_mbox(os.path.join(os.path.dirname(core.__file__), "demo.mbox"))
            with st.spinner(f"Analysing {len(emails)} emails with the Trialwise pipeline…"):
                ss.rows, info = core.analyse(emails)
            ss.source = "live scan"
            ss.payloads = info.get("payloads", [])
            ss.stats = {"fetched": len(emails),
                        "sent": info.get("totals", {}).get("sent",
                                sum(str(r.get("passed_filter")).lower() == "true" for r in ss.rows))}
    except core.PipelineMissing as e:
        st.error(str(e))
    except Exception as e:
        st.error(f"Scan failed: {e}. Tip: tick 'No internet' in the sidebar to show saved results.")

# ---------- 3. upcoming charges ----------
if ss.rows is not None:
    active, cancelled = core.upcoming(ss.rows)
    if ss.stats:
        st.caption(f"{ss.stats['fetched']} emails fetched · {ss.stats['sent']} sent to the model "
                   f"(promos skipped, personal data removed) · {len(active) + len(cancelled)} subscriptions found")
    else:
        st.caption(f"Showing {ss.source}")

    st.subheader("3 · Upcoming charges")
    if not active:
        st.write("No upcoming charges found.")
    total = 0.0
    for c in active:
        with st.container(border=True):
            left, right = st.columns([3, 2])
            name = c["service"] if not c["unknown"] else "❓ Unknown service"
            badge = EVENT_LABEL.get(c["event"], "Subscription")
            left.markdown(f"**{name}**  \n:gray[{badge}{' · trial' if c['is_trial'] and 'rial' not in badge else ''}]")
            if c["price"] is not None:
                price = f"{CUR.get(c['currency'], c['currency'] + ' ')}{c['price']:.2f} {PERIOD.get(c['period'], '')}"
                total += c["price"] if c["currency"] == "CHF" else 0
            else:
                price = "price not in email"
            if c["charge_date"]:
                d = c["days_left"]
                when = "today" if d == 0 else f"in {d} days" if d and d > 0 else f"{-d} days ago"
                right.markdown(f"**{price}**  \nnext charge {c['charge_date'].strftime('%d %b')} · **{when}**")
            else:
                right.markdown(f"**{price}**  \n:gray[no charge date in email]")

            # 4. correct unknown service
            if c["unknown"]:
                with st.form(f"fix_{c['id']}"):
                    st.caption(f"The email doesn't say which service this is. Original: “{c['service'] or 'empty'}”")
                    new = st.text_input("What is it?", key=f"name_{c['id']}", placeholder="e.g. a music app")
                    if st.form_submit_button("Save name") and new.strip():
                        core.save_correction(c["id"], new)
                        st.rerun()
            elif c["corrected"]:
                st.caption("✏️ Name corrected by you")

            # 5. user decides
            b1, b2, _ = st.columns([1, 1, 2])
            if b1.button("😮 I'd forgotten", key=f"forgot_{c['id']}"):
                core.log_action(c["id"], c["service"], "forgotten")
                st.toast(f"Logged: you'd forgotten {c['service'] or 'this'}")
            if b2.button("✋ Cancel", key=f"cancel_{c['id']}"):
                core.log_action(c["id"], c["service"], "cancel_intent")
                st.toast("Logged. Trialwise never cancels for you: open the service to cancel.")

    if cancelled:
        with st.expander(f"Already cancelled ({len(cancelled)})"):
            for c in cancelled:
                st.write(f"• {c['service']}: cancelled, no more charges")

    if ss.get("payloads"):
        with st.expander("Privacy: exactly what was sent to the model"):
            st.caption("Subject and redacted text only. Names, addresses, numbers and links are replaced.")
            for p in ss.payloads:
                st.code(f"{p.get('sender_domain')} | {p.get('subject')}\n{(p.get('text') or '')[:400]}", language=None)

    log = core.read_actions()
    if log:
        with st.expander(f"Your decisions ({len(log)})"):
            st.dataframe(log, hide_index=True, use_container_width=True)

st.divider()
st.caption("Prototype for CS-500 Demo Day · synthetic data · the user decides every action")
