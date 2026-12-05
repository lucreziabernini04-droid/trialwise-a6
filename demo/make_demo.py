"""
make_demo.py - synthetic emails for the Trialwise live demo (Era, A7)

All services, people and amounts are FICTIONAL. No real brand, no personal data.
Dates are relative to the day you run the script, so the demo never looks stale
(trials end "in 3 days" on Demo Day too).

    python make_demo.py              -> writes demo/demo.mbox (offline backup + local test)
    python make_demo.py --eml        -> also writes demo/eml/*.eml (one file per email)

To put the emails into the demo Gmail account, use:
    python gmail_reader.py load-demo
which inserts demo.mbox into the account with the Gmail API (keeps the fake senders).
"""
import argparse
import mailbox
import os
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime, make_msgid

DEMO_TO = "trialwise.demo@example.com"   # replaced by the real demo address at insert time


def d(days):  # date relative to today
    return date.today() + timedelta(days=days)


def nice(x):  # "12 December 2026"
    return x.strftime("%-d %B %Y") if os.name != "nt" else x.strftime("%d %B %Y")


def build():
    t = date.today()
    E = []

    def add(sent_days_ago, sender_name, sender, subject, body, kind):
        E.append(dict(when=t - timedelta(days=sent_days_ago), sender_name=sender_name, sender=sender,
                      subject=subject, body=body.strip(), kind=kind))

    # --- real subscription events (should be detected) ---
    add(4, "StreamBox", "no-reply@streambox.example", "Your 7-day free trial has started",
        f"""Hi Alex,
Welcome to StreamBox Premium! Your free trial has started today.
Your trial ends on {nice(d(3))}. After that, your subscription renews automatically
at CHF 12.90 per month and your card will be charged on {nice(d(3))}.
Cancel anytime in Account > Subscription before {nice(d(3))} to avoid being charged.
The StreamBox team""", "trial_started")

    add(2, "FitPulse", "hello@fitpulse.example", "Your FitPulse trial ends in 5 days",
        f"""Hi Alex,
Just a reminder: your FitPulse Plus free trial ends on {nice(d(5))}.
Unless you cancel, you will be charged CHF 9.90 per month starting {nice(d(5))}.
Manage your plan in the app under Settings > Membership.""", "trial_ending")

    add(6, "CloudVault", "billing@cloudvault.example", "Your CloudVault plan renews soon",
        f"""Hello,
Your CloudVault 200 GB plan will renew automatically on {nice(d(9))}.
Amount: EUR 29.99 (yearly). No action is needed if you want to keep your files safe.
To change or cancel your plan, visit your account settings.""", "renewal_upcoming")

    add(10, "Lingua Go", "team@linguago.example", "Changes to your Lingua Go subscription",
        f"""Hi Alex,
We're writing to let you know about a price change. From your next billing date,
{nice(d(14))}, your Lingua Go Pro subscription will cost USD 8.99 per month instead of USD 6.99.
If you don't want to continue, you can cancel your subscription at any time before then.""", "price_change")

    add(1, "NewsDaily+", "support@newsdaily.example", "We can't process your payment",
        f"""Hi Alex,
We're having some trouble collecting your NewsDaily+ payment of CHF 7.00.
Please update your payment method. We'll try again on {nice(d(2))}.""", "payment_failed")

    add(20, "Payments", "receipts@paygate.example", "Receipt for your payment",
        f"""Thank you for your payment.
Merchant: SVC*KX4471 MEDIA
Amount: CHF 4.50 - monthly subscription
Next payment: {nice(d(11))}
This receipt was issued by PayGate on behalf of the merchant.""", "unknown_service")

    add(15, "PhotoLab", "no-reply@photolab.example", "Your PhotoLab subscription has been cancelled",
        """Hi Alex,
As requested, your PhotoLab Studio subscription has been cancelled.
You won't be charged again. You can keep using Studio until the end of your current period.""", "cancelled")

    # --- tricky emails (should NOT be detected) ---
    add(3, "StreamBox", "offers@streambox.example", "Get 50% off your first 3 months",
        """Limited-time offer! Order now and get 50% off. Use code HALFPRICE.
Shop now - offer ends Sunday. Buy 1, get 1 free on gift cards.""", "promo")

    add(1, "QuickEats", "deals@quickeats.example", "Restaurants near you",
        """Order now - CHF 0 Delivery Fee at Pizza Nova. Order now - Sushi Point 20% off.
Order now - Burger Barn. Thanks for your QuickEats Club membership!""",
        "promo")

    add(8, "Nordic Home", "orders@nordichome.example", "Your order has shipped",
        """Your order is on its way! 1 x Desk lamp, CHF 39.00. Estimated delivery: 2-3 days.
Track your parcel in your account.""", "one_off_order")
    return E


def to_message(e):
    m = EmailMessage()
    m["From"] = f'{e["sender_name"]} <{e["sender"]}>'
    m["To"] = DEMO_TO
    m["Subject"] = e["subject"]
    dt = datetime.combine(e["when"], datetime.min.time()).replace(hour=9, tzinfo=timezone.utc)
    m["Date"] = format_datetime(dt)
    m["Message-ID"] = make_msgid(domain="trialwise-demo.example")
    m["X-Trialwise-Demo"] = e["kind"]          # ground truth for the demo, never shown to the model
    m.set_content(e["body"])
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__) or ".", "demo.mbox"))
    ap.add_argument("--eml", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out):
        os.remove(a.out)
    box = mailbox.mbox(a.out)
    emails = build()
    for e in emails:
        box.add(to_message(e))
    box.flush()
    box.close()
    if a.eml:
        folder = os.path.join(os.path.dirname(a.out), "eml")
        os.makedirs(folder, exist_ok=True)
        for i, e in enumerate(emails, 1):
            with open(os.path.join(folder, f"{i:02d}_{e['kind']}.eml"), "wb") as f:
                f.write(bytes(to_message(e)))
    print(f"{len(emails)} synthetic emails written to {a.out}")


if __name__ == "__main__":
    main()
