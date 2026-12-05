"""
demo_core.py - logic behind the demo screens (no UI code here, so it can be tested).

The app does NO extraction of its own: every detection comes from the frozen
pipeline's analyse_emails(). This file only sorts, displays and logs.
"""
import csv
import json
import os
import sys
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.environ.get("TRIALWISE_PIPELINE_DIR", os.path.dirname(HERE))  # repo root by default
CACHE = os.path.join(HERE, "cache_results.json")
CORRECTIONS = os.path.join(HERE, "corrections.json")
ACTIONS = os.path.join(HERE, "actions_log.csv")

UNKNOWN_HINTS = ("*", "unknown", "paygate", "payment", "merchant", "svc")
# A "name" that is only a generic word (e.g. "MEDIA" from a card descriptor) is not a service.
GENERIC_NAMES = {"media", "service", "services", "payment", "payments", "merchant", "online", "digital",
                 "store", "shop", "app", "apps", "subscription", "subscriptions", "billing", "receipt"}


class PipelineMissing(RuntimeError):
    pass


def load_pipeline():
    """Import the frozen pipeline. Fails loudly instead of falling back to own extraction."""
    if PIPELINE_DIR not in sys.path:
        sys.path.insert(0, PIPELINE_DIR)
    try:
        import pipeline
    except Exception as e:
        raise PipelineMissing(f"Cannot import pipeline.py from {PIPELINE_DIR}: {e}")
    if not hasattr(pipeline, "analyse_emails"):
        raise PipelineMissing("pipeline.py has no analyse_emails() yet: pull the a7-frozen version.")
    return pipeline


def pipeline_version():
    """Git tag/commit of the pipeline folder, shown in the app so anyone can check what ran."""
    try:
        import subprocess
        out = subprocess.run(["git", "-C", PIPELINE_DIR, "describe", "--tags", "--always", "--dirty"],
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def analyse(emails):
    """emails: list of dicts {id, domain, date, subject, text} -> (rows, info).

    Calls pipeline.analyse_emails(), which returns (rows, info):
    info = {"usage", "totals": {"emails", "passed_filter", "sent"}, "payloads": what was sent}.
    """
    pipeline = load_pipeline()
    result = pipeline.analyse_emails(emails)
    rows, info = result if isinstance(result, tuple) else (result, {})
    rows = [dict(r) for r in rows]
    save_cache(rows)
    return rows, info


def save_cache(rows):
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump({"saved_at": datetime.now().isoformat(timespec="seconds"),
                   "pipeline_version": pipeline_version(), "rows": rows}, f, indent=1, default=str)


def load_cache():
    if not os.path.exists(CACHE):
        return None
    with open(CACHE, encoding="utf-8") as f:
        return json.load(f)


def _truthy(v):
    return str(v).strip().lower() in ("true", "1", "yes")


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _date(v):
    try:
        return date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return None


def is_unknown_service(name):
    n = (name or "").strip().lower()
    return not n or n in GENERIC_NAMES or any(h in n for h in UNKNOWN_HINTS)


def load_corrections():
    if os.path.exists(CORRECTIONS):
        with open(CORRECTIONS, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_correction(email_id, new_name):
    c = load_corrections()
    c[email_id] = new_name.strip()
    with open(CORRECTIONS, "w", encoding="utf-8") as f:
        json.dump(c, f, indent=1)
    log_action(email_id, new_name, "corrected_service")


def upcoming(rows, today=None):
    """Detected subscriptions, one card per service, soonest charge first."""
    today = today or date.today()
    corr = load_corrections()
    cards = {}
    for r in rows:
        if not _truthy(r.get("is_subscription_related")) or not _truthy(r.get("passed_filter", True)):
            continue
        event = (r.get("event_type") or "").strip()
        service = corr.get(r.get("id"), r.get("service") or "")
        card = {
            "id": r.get("id"),
            "service": service,
            "unknown": is_unknown_service(service) and r.get("id") not in corr,
            "corrected": r.get("id") in corr,
            "event": event,
            "is_trial": _truthy(r.get("is_trial")),
            "price": _num(r.get("price")),
            "currency": (r.get("currency") or "").strip(),
            "period": (r.get("billing_period") or "").strip(),
            "charge_date": _date(r.get("charge_date")),
            "email_date": r.get("email_date"),
            "subject": r.get("subject_clean", ""),
            "confidence": _num(r.get("confidence")),
        }
        card["days_left"] = (card["charge_date"] - today).days if card["charge_date"] else None
        key = (service or r.get("id") or "").lower()
        old = cards.get(key)
        # keep the most recent email per service (latest information wins)
        if old is None or str(card["email_date"]) >= str(old["email_date"]):
            cards[key] = card
    active = [c for c in cards.values() if c["event"] != "cancelled"]
    cancelled = [c for c in cards.values() if c["event"] == "cancelled"]
    active.sort(key=lambda c: (c["days_left"] is None, c["days_left"] if c["days_left"] is not None else 0))
    return active, cancelled


def log_action(email_id, service, action):
    new = not os.path.exists(ACTIONS)
    with open(ACTIONS, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["timestamp", "email_id", "service", "action"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), email_id, service, action])


def read_actions():
    if not os.path.exists(ACTIONS):
        return []
    with open(ACTIONS, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def reset_demo():
    for p in (CORRECTIONS, ACTIONS):
        if os.path.exists(p):
            os.remove(p)
