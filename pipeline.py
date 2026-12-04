"""
pipeline.py - finds trials and subscriptions in a Gmail Takeout export (.mbox).

Steps for each email:
  1. read sender, subject, date and text (on your computer)
  2. keyword filter: emails that clearly are not about trials/subscriptions are skipped
     and NEVER sent anywhere
  3. privacy.redact() removes sensitive data from what is left
  4. only for those emails: sender DOMAIN (e.g. apple.com), date, cleaned subject and the
     first MAX_CHARS characters of the cleaned text are sent to the LLM
  5. the LLM answers with a few fields only (service, price, date...), which are checked again

Usage:
  python pipeline.py trialwise.mbox --dry-run   # sends NOTHING: writes sent_preview.jsonl
                                                # so you can read exactly what would be sent
  python pipeline.py trialwise.mbox             # real run, writes results.csv
  python pipeline.py trialwise.mbox --limit 5   # only 5 new emails
  If it stops (daily limit, Ctrl+C), run it again: emails already analysed are skipped.
  --fresh redoes everything from scratch.

From an app (same steps, same results as the command line):
  from pipeline import analyse_emails, email_from_bytes
  emails = [email_from_bytes(raw) for raw in raw_messages]   # e.g. Gmail API, format="raw", base64url-decoded
  rows, info = analyse_emails(emails)   # rows: one dict per email (FIELDS); info: tokens, counts, what was sent

Files written (all stay on your computer):
  sent_preview.jsonl  exactly what would be / was sent to the LLM (cleaned)
  results.csv         one row per email: extracted fields, no email text
  run_log.json        counts, removed items per type, tokens used
"""

import argparse
import calendar
import csv
import hashlib
import html
import io
import json
import mailbox
import os
import re
import signal
import sys
import time
from datetime import date, datetime
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr, parsedate_to_datetime

from dotenv import find_dotenv, load_dotenv

from names import is_store
from privacy import redact

try:  # optional custom filter (prefilter.py in this folder): see the template for how it works
    import prefilter
except ImportError:
    prefilter = None

MAX_CHARS = 1500  # characters of cleaned text sent per email

KEYWORDS = re.compile(
    r"\b("
    r"trial|free trial|subscription|subscribed|renew\w*|membership|billing|"                     # EN
    r"prova gratuita|periodo di prova|abbonament\w+|rinnov\w+|addebit\w+|"                      # IT
    r"essai|abonnement\w*|renouvel\w+|"                                                         # FR
    r"abo|probeabo|probezeit\w*|testphase|testzeitraum|kostenlos testen|verlängerung|"          # DE
    r"prueba gratuita|periodo de prueba|suscrip\w+|renovaci\w+|"                                # ES
    r"teste grátis|avaliação gratuita|assinatura|renovação|"                                    # PT
    r"proefperiode|verlenging|"                                                                 # NL
    r"provperiod\w*|prenumeration\w*|abonnemang\w*|förnyelse\w*|förnya\w*|"                     # SV
    r"prøveperiode|abonnementet|fornyelse|"                                                     # DA / NO
    r"okres próbny|okresu próbnego|subskrypcj\w+|abonament\w*|odnowieni\w+|"                    # PL
    r"zkušební\w*|předplatné\w*|obnovení|"                                                      # CS
    r"provă gratuită|abonament|reînnoire|"                                                      # RO
    r"abonim\w*|provë falas|rinovim\w*|"                                                        # SQ
    r"пробн\w+|подписк\w+|продлени\w+"                                                          # RU / UK
    r")\b"
    # Chinese / Japanese / Korean have no word boundaries: matched separately
    r"|试用|订阅|续订|续费|自动续|試用|訂閱|續訂|無料体験|サブスク|定期購入|更新|무료 체험|구독|갱신",
    re.I,
)


def keyword_match(subject, text, extra=()):
    """The default filter: True if a trial/subscription word appears in subject or text."""
    blob = subject + "\n" + text
    return bool(KEYWORDS.search(blob)) or any(w.lower() in blob.lower() for w in extra)


def passes_filter(em, extra=()):
    """Decides if an email may be sent to the LLM. Uses prefilter.decide() when prefilter.py exists."""
    kw = keyword_match(em["subject"], em["text"], extra)
    return bool(prefilter.decide(em, kw)) if prefilter else kw

EVENT_TYPES = {
    "trial_started", "trial_ending", "trial_ended", "subscription_started", "renewal_upcoming",
    "charged", "price_change", "cancelled", "promotion", "other",
}
PERIODS = {"weekly", "monthly", "yearly", "one_time", "unknown"}

SYSTEM_PROMPT = """You read ONE email and extract subscription / free-trial information.
Answer ONLY with a JSON object with exactly these keys:
{
  "is_subscription_related": true/false,  // true only if it concerns a trial or subscription the RECIPIENT actually has (started, ending, renewing, charged, cancelled, price change). Marketing that only invites to start a trial = false.
  "is_trial": true/false,                 // true if it is a free trial
  "event_type": one of ["trial_started","trial_ending","trial_ended","subscription_started","renewal_upcoming","charged","price_change","cancelled","promotion","other"],
  "service": string or null,              // the PRODUCT the recipient pays for, short name without company prefix or plan, e.g. "Netflix", "iCloud+", "Goodnotes". Never the store or payment channel (Apple, App Store, Google Play, PayPal, Stripe): in store receipts use the app named in the purchase line. If only a company is named, use it.
  "price": number or null,                // amount of the next or current charge, e.g. 14.90
  "currency": string or null,             // ISO code, e.g. "CHF", "EUR", "USD"
  "billing_period": one of ["weekly","monthly","yearly","one_time","unknown"],
  "charge_date": "YYYY-MM-DD" or null,    // date of the NEXT charge or end of trial. Compute it from the email date if the text says e.g. "in 3 days".
  "confidence": number between 0 and 1
}
Rules: never copy names, addresses, account/contract/order numbers or any personal data into the answer.
Placeholders like [NUMBER] or [NAME] are removed data: ignore them. If unsure, use null."""


# ---------- reading the emails ----------

def html_to_text(s: str) -> str:
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return html.unescape(s)


def get_text(msg) -> str:
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    try:
        content = part.get_content()
    except Exception:
        payload = part.get_payload(decode=True) or b""
        content = payload.decode("utf-8", errors="replace")
    if part.get_content_type() == "text/html":
        content = html_to_text(content)
    content = re.sub(r"[ \t ​‌͏]+", " ", content)
    return re.sub(r"\n\s*\n+", "\n", content).strip()


def resolve_mbox_path(path):
    """Apple Mail exports a FOLDER called X.mbox with a file named 'mbox' inside: accept both."""
    path = path.rstrip("/")
    if os.path.isdir(path):
        inner = os.path.join(path, "mbox")
        if os.path.isfile(inner):
            return inner
        sys.exit(f"'{path}' is a folder but has no 'mbox' file inside.")
    if not os.path.isfile(path):
        sys.exit(f"File not found: '{path}'. Run the command from the trialwise folder.")
    return path


def parse_message(msg):
    """One email (email.message object) -> the dict every step below works on."""
    raw_id = str(msg.get("Message-ID", "")) + str(msg.get("Date", ""))
    email_id = hashlib.sha1(raw_id.encode()).hexdigest()[:10]  # short hash, not the real ID
    sender = parseaddr(str(msg.get("From", "")))[1]
    domain = sender.split("@")[-1].lower() if "@" in sender else ""
    try:
        d = parsedate_to_datetime(str(msg.get("Date"))).date().isoformat()
    except Exception:
        d = ""
    return {
        "id": email_id,
        "domain": domain,
        "date": d,
        "subject": str(msg.get("Subject", "") or ""),
        "text": get_text(msg),
    }


def email_from_bytes(raw: bytes):
    """For the app: a raw RFC 822 email (e.g. Gmail API, format='raw', base64url-decoded) -> email dict."""
    # parse() through a file, like the .mbox reader, so line endings are handled the same way
    return parse_message(BytesParser(policy=policy.default).parse(io.BytesIO(raw)))


def read_mbox(path):
    path = resolve_mbox_path(path)
    box = mailbox.mbox(path, factory=lambda f: BytesParser(policy=policy.default).parse(f))
    for msg in box:
        if msg is None:
            continue
        yield parse_message(msg)


# ---------- LLM ----------

def make_client():
    from openai import OpenAI
    key = os.getenv("GROQ_API_KEY")
    if not key:
        sys.exit("GROQ_API_KEY missing: check the .env file in this folder.")
    base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    return OpenAI(api_key=key, base_url=base_url)


class DailyLimitReached(Exception):
    pass


def call_llm(client, model, payload, usage, pause, hint=None):
    user_msg = (
        f"Sender domain: {payload['sender_domain']}\nEmail date: {payload['email_date']}\n"
        f"Subject: {payload['subject']}\n\n{payload['text']}"
    )
    if hint:
        user_msg += f"\n\nNOTE: {hint}"
    kwargs = dict(
        model=model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}],
    )
    if "gpt-oss" in model:
        kwargs["reasoning_effort"] = "low"  # fewer tokens, fits the free-tier limits
    for attempt in range(6):
        try:
            resp = client.chat.completions.create(**kwargs)
            if resp.usage:
                usage["prompt_tokens"] += resp.usage.prompt_tokens or 0
                usage["completion_tokens"] += resp.usage.completion_tokens or 0
            usage["calls"] += 1
            time.sleep(pause)
            return json.loads(resp.choices[0].message.content)
        except Exception as e:
            msg = str(e)
            if "per day" in msg.lower() or "TPD" in msg or "RPD" in msg:
                raise DailyLimitReached(msg[:200])
            if "429" in msg or "rate" in msg.lower():
                wait = 10 * (attempt + 1)
                print(f"  rate limit, waiting {wait}s...")
                time.sleep(wait)
            elif "reasoning_effort" in msg and "reasoning_effort" in kwargs:
                kwargs.pop("reasoning_effort")
            else:
                print(f"  error: {msg[:200]}")
                return None
    return None


def clean_output(d, my_names):
    """Keep only the expected fields, with the expected types. Anything else is dropped."""
    if not isinstance(d, dict):
        return None

    def as_float(x):
        try:
            return round(float(str(x).replace(",", ".").replace("'", "")), 2)
        except (TypeError, ValueError):
            return None

    service = d.get("service")
    if isinstance(service, str) and service.strip():
        service = redact(service.strip()[:60], my_names)[0]
    else:
        service = None
    currency = d.get("currency")
    currency = currency.upper() if isinstance(currency, str) and re.fullmatch(r"[A-Za-z]{3}", currency) else None
    charge_date = d.get("charge_date")
    try:
        charge_date = date.fromisoformat(charge_date).isoformat() if charge_date else None
    except (TypeError, ValueError):
        charge_date = None
    event = d.get("event_type") if d.get("event_type") in EVENT_TYPES else "other"
    period = d.get("billing_period") if d.get("billing_period") in PERIODS else "unknown"
    conf = as_float(d.get("confidence"))
    return {
        "is_subscription_related": bool(d.get("is_subscription_related")),
        "is_trial": bool(d.get("is_trial")),
        "event_type": event,
        "service": service,
        "price": as_float(d.get("price")),
        "currency": currency,
        "billing_period": period,
        "charge_date": charge_date,
        "confidence": max(0.0, min(1.0, conf)) if conf is not None else None,
    }


def add_period(d: date, period: str) -> date:
    if period == "weekly":
        return date.fromordinal(d.toordinal() + 7)
    months = 1 if period == "monthly" else 12
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def next_charge(row):
    """Receipts often give the date of the charge that just happened. What the user needs is the
    NEXT one, so a date on/before the email date is moved forward by the billing period."""
    if row.get("event_type") not in ("charged", "renewal_upcoming", "subscription_started"):
        return
    if row.get("billing_period") not in ("weekly", "monthly", "yearly"):
        return
    try:
        c, e = date.fromisoformat(row["charge_date"]), date.fromisoformat(row["email_date"])
    except (KeyError, TypeError, ValueError):
        return
    while c <= e:
        c = add_period(c, row["billing_period"])
    row["charge_date"] = c.isoformat()


def fix_store_name(out, client, model, payload, usage, pause, my_names, totals):
    """If the answer names a store or payment channel (Apple, App Store, Google Play, PayPal...)
    instead of the product, ask once more for the product. If the email does not name it,
    the service is left empty (shown as unknown) instead of being wrong."""
    if not out or not is_store(out.get("service")):
        return out
    totals["store_name_retries"] = totals.get("store_name_retries", 0) + 1
    hint = (f'"{out["service"]}" is the store or payment channel, not the product. Answer again: '
            "\"service\" must be the app or product the recipient pays for, or null if the email does not name it.")
    retry = clean_output(call_llm(client, model, payload, usage, pause, hint=hint), my_names)
    if retry and retry.get("service") and not is_store(retry.get("service")):
        out["service"] = retry.get("service")
    else:
        out["service"] = None
    return out


def load_config():
    """Settings from .env (same for the command line and the app)."""
    load_dotenv(find_dotenv(usecwd=True))
    return {
        "my_names": [n for n in os.getenv("MY_NAMES", "").split(",") if n.strip()],
        # more words in your language, comma separated, e.g. EXTRA_KEYWORDS=prøveperiode,abonnement
        "extra": [w.strip() for w in os.getenv("EXTRA_KEYWORDS", "").split(",") if w.strip()],
        # senders that must never be sent, e.g. EXCLUDE_DOMAINS=notion.so,slack.com (subdomains included)
        "excluded": [d.strip().lower().lstrip("@.") for d in os.getenv("EXCLUDE_DOMAINS", "").split(",") if d.strip()],
        "model": os.getenv("LLM_MODEL", "openai/gpt-oss-120b"),
        "pause": float(os.getenv("PAUSE_SECONDS", "8")),
    }


def screen(em, cfg):
    """Steps 2-3 for one email: domain exclusion, filter, redacted subject. Returns (row, passed, excluded, counts)."""
    is_excluded = any(em["domain"] == d or em["domain"].endswith("." + d) for d in cfg["excluded"])
    passed = not is_excluded and passes_filter(em, cfg["extra"])
    subject_clean, counts = redact(em["subject"], cfg["my_names"])
    row = {"id": em["id"], "email_date": em["date"], "sender_domain": em["domain"],
           "subject_clean": subject_clean, "passed_filter": passed}
    return row, passed, is_excluded, counts


def make_payload(em, row, cfg):
    """Step 4: exactly what may leave the computer for one email. Returns (payload, counts)."""
    text_clean, counts = redact(em["text"], cfg["my_names"])
    payload = {"id": em["id"], "sender_domain": em["domain"], "email_date": em["date"],
               "subject": row["subject_clean"], "text": text_clean[:MAX_CHARS]}
    return payload, counts


def extract(payload, client, cfg, usage, totals):
    """Step 5: LLM answer, checked, with the second pass for store names."""
    out = clean_output(call_llm(client, cfg["model"], payload, usage, cfg["pause"]), cfg["my_names"])
    return fix_store_name(out, client, cfg["model"], payload, usage, cfg["pause"], cfg["my_names"], totals)


def analyse_emails(emails, client=None, cfg=None):
    """Entry point for the app: the same steps as the command line, on emails you already have.

    emails: iterable of dicts with "id", "domain", "date", "subject", "text"
            (from read_mbox(), or email_from_bytes() for emails fetched from Gmail).
    Returns (rows, info): rows = one dict per email with the FIELDS columns (no email text);
    info = {"usage": tokens used, "totals": counts, "payloads": what was sent, for a privacy view}.
    Raises DailyLimitReached if the provider's daily limit is hit.
    """
    cfg = cfg or load_config()
    client = client or make_client()
    usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
    totals, rows, payloads = {"emails": 0, "passed_filter": 0, "sent": 0}, [], []
    for em in emails:
        totals["emails"] += 1
        row, passed, _, _ = screen(em, cfg)
        if passed:
            totals["passed_filter"] += 1
            payload, _ = make_payload(em, row, cfg)
            payloads.append(payload)
            out = extract(payload, client, cfg, usage, totals)
            totals["sent"] += 1
            if out:
                row.update(out)
        next_charge(row)
        rows.append({k: row.get(k) for k in FIELDS})
    return rows, {"usage": usage, "totals": totals, "payloads": payloads}


# ---------- main ----------

FIELDS = ["id", "email_date", "sender_domain", "subject_clean", "passed_filter",
          "is_subscription_related", "is_trial", "event_type", "service", "price",
          "currency", "billing_period", "charge_date", "confidence"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mbox")
    ap.add_argument("--dry-run", action="store_true", help="send nothing, only write sent_preview.jsonl")
    ap.add_argument("--limit", type=int, default=0, help="max number of emails sent to the LLM")
    ap.add_argument("--out", default="results.csv")
    ap.add_argument("--fresh", action="store_true", help="ignore previous results and redo everything")
    args = ap.parse_args()

    cfg = load_config()
    my_names = cfg["my_names"]
    filter_used = "prefilter.py" if prefilter else "default keywords"
    if prefilter:
        filter_used += " sha1:" + hashlib.sha1(open(prefilter.__file__, "rb").read()).hexdigest()[:10]
    print(f"filter: {filter_used}")
    model = cfg["model"]
    client = None if args.dry_run else make_client()

    totals = {"emails": 0, "excluded_domain": 0, "passed_filter": 0, "already_done": 0, "sent": 0}
    # resume: emails already analysed in a previous run (same results file) are not sent again
    done = {}
    if not args.dry_run and not args.fresh and os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as f:
            done = {r["id"]: r for r in csv.DictReader(f) if r.get("event_type")}
    stop = {"now": False}

    def on_ctrl_c(*_):
        if stop["now"]:
            sys.exit("Stopped without saving.")
        stop["now"] = True
        print("\nStopping: no more emails will be sent, saving results... (Ctrl+C again to quit now)")

    signal.signal(signal.SIGINT, on_ctrl_c)
    removed: dict[str, int] = {}
    usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
    rows = []

    with open("sent_preview.jsonl", "w", encoding="utf-8") as preview:
        for em in read_mbox(args.mbox):
            totals["emails"] += 1
            row, passed, is_excluded, c1 = screen(em, cfg)
            if is_excluded:
                totals["excluded_domain"] += 1

            if passed and em["id"] in done:
                totals["passed_filter"] += 1
                totals["already_done"] += 1
                # keep sent_preview.jsonl complete: it is the record of what was sent
                payload, _ = make_payload(em, row, cfg)
                preview.write(json.dumps(payload, ensure_ascii=False) + "\n")
                row.update({k: v for k, v in done[em["id"]].items() if k in FIELDS and k not in row})
            elif passed and not stop["now"] and (not args.limit or totals["sent"] < args.limit):
                totals["passed_filter"] += 1
                payload, c2 = make_payload(em, row, cfg)
                for k, v in list(c1.items()) + list(c2.items()):
                    removed[k] = removed.get(k, 0) + v
                preview.write(json.dumps(payload, ensure_ascii=False) + "\n")

                if client:
                    print(f"[{totals['sent'] + 1}] {em['domain']} | {row['subject_clean'][:60]}")
                    try:
                        out = extract(payload, client, cfg, usage, totals)
                    except DailyLimitReached as e:
                        print(f"\nDaily limit reached ({e}).\nResults so far are saved: run the same command "
                              "tomorrow and it continues from here.")
                        stop["now"], out = True, None
                    if out:
                        row.update(out)
                    if out is not None or not stop["now"]:
                        totals["sent"] += 1
            elif passed:
                totals["passed_filter"] += 1
            rows.append(row)

    if not args.dry_run:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            for r in rows:
                next_charge(r)
                w.writerow({k: r.get(k) for k in FIELDS})

    if not usage["calls"] and os.path.exists("run_log.json"):
        # nothing was sent this time: keep the token counts of the last real run (used for the cost)
        usage = json.load(open("run_log.json")).get("usage", usage)
    log = {"run_at": datetime.now().isoformat(timespec="seconds"), "model": None if args.dry_run else model,
           "dry_run": args.dry_run, "filter": filter_used, **totals, "removed_items": removed, "usage": usage}
    with open("run_log.json", "w", encoding="utf-8") as f:
        json.dump(log, f, indent=2)

    print("\n--- summary ---")
    print(f"emails in file:        {totals['emails']}")
    print(f"excluded by domain:    {totals['excluded_domain']}")
    print(f"passed keyword filter: {totals['passed_filter']}")
    print(f"already done before:   {totals['already_done']}")
    print(f"sent to the LLM:       {totals['sent']}" + ("  (dry run: nothing sent)" if args.dry_run else ""))
    if totals.get("store_name_retries"):
        print(f"asked again (store instead of product): {totals['store_name_retries']}")
    print(f"items removed:         {removed}")
    if args.dry_run:
        print("Open sent_preview.jsonl to read exactly what would be sent.")
    else:
        print(f"tokens used:           {usage}")
        print(f"results saved in {args.out}")


if __name__ == "__main__":
    main()
