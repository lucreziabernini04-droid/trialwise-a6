"""
a7_metrics.py - the A7 decision metric, exactly as frozen in the A6 deck (slide 17 and appendix).

  PRIMARY: alerts with service, price and charge date ALL correct.
           Success if the lower bound of the 95% Wilson interval is above 70%,
           and pooled recall >= 80%. Failure if the upper bound is below 70%. Otherwise inconclusive.
  SUPPORTING: precision, recall, accuracy per field, false alarms per inbox per month,
           rules-only baseline on the same labels, tokens per month (for the cost per user).

Evaluation only: it reads results.csv and labels.csv and changes nothing in the pipeline.
No pandas needed.

Usage (in the folder with results.csv and labels.csv):
  held-out inbox (labelled run):   python a7_metrics.py
  dev inbox (re-run of A6 labels): python a7_metrics.py --before results_a6.csv
  pool several inboxes:            python a7_metrics.py --pool jakub.json tobias.json

Writes a7_metrics.json: counts only, no email text and no service names, safe to share.

How a field counts:
  service  right product = what the user would recognise ("Spotify Premium" for "Spotify" is right;
           "Apple" for "iCloud+" is wrong). Uses names.same_product, the rule fixed on 1 Dec.
  price / date  "ok" or "n/a" (the email does not contain it, and the model left it empty) is correct,
           "wrong" is wrong. An alert with a field not labelled yet is left out and reported.
  Alerts = emails the system flagged that ARE real subscription events (false alarms are measured
           by precision, a supporting KPI), as in the receipt benchmark the 70% bar is based on.
"""

import argparse
import csv
import json
import math
import os
import re
from datetime import date

from names import same_product

BAR, RECALL_FLOOR = 0.70, 0.80


def wilson(k, n, z=1.96):
    if not n:
        return float("nan"), float("nan"), float("nan")
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def fmt(k, n):
    p, lo, hi = wilson(k, n)
    return f"{k}/{n} = {p:.0%} (95% CI {lo:.0%}-{hi:.0%})" if n else "-"


def num(x):
    try:
        return round(float(str(x).replace(",", ".")), 2)
    except ValueError:
        return None


def verdict(m):
    _, lo, hi = wilson(m["all_ok"], m["alerts_judged"])
    recall = m["tp"] / (m["tp"] + m["fn"]) if m["tp"] + m["fn"] else float("nan")
    if lo > BAR and recall >= RECALL_FLOOR:
        return "SUCCESS"
    if hi < BAR:
        return "FAILURE"
    if recall < RECALL_FLOOR and lo > BAR:
        return "INCONCLUSIVE (fields pass, recall below the 80% floor)"
    return "INCONCLUSIVE"


def report(m, title):
    out = [f"# A7 metric - {title}", "",
           f"PRIMARY  all fields correct: {fmt(m['all_ok'], m['alerts_judged'])}   bar: lower bound > 70%",
           f"         recall:             {fmt(m['tp'], m['tp'] + m['fn'])}   floor: >= 80%",
           f"         -> {verdict(m)}", "",
           "Supporting",
           f"  precision:                 {fmt(m['tp'], m['tp'] + m['fp'])}",
           f"  service right product:     {fmt(m['service_ok'], m['alerts_judged'])}",
           f"  price correct:             {fmt(m['price_ok'], m['alerts_judged'])}",
           f"  charge date correct:       {fmt(m['date_ok'], m['alerts_judged'])}",
           f"  rules-only baseline:       recall {fmt(m['rules_tp'], m['tp'] + m['fn'])}, "
           f"precision {fmt(m['rules_tp'], m['rules_flagged'])} (keyword filter flags everything it passes; "
           "it extracts no service, price or date)"]
    if m.get("months"):
        out.append(f"  false alarms per month:    {m['fp'] / m['months']:.1f} ({m['fp']} over {m['months']:.1f} months of email)")
    if m.get("tokens"):
        out.append(f"  tokens:                    {m['tokens']} for this inbox (cost per user: Tobias)")
    if m.get("alerts_unjudged"):
        why = ("have no verified reference value in the A6 labels (field marked wrong or not labelled): left out"
               if m.get("dev") else "have a field not labelled yet: left out. Label them and re-run")
        out.append(f"\n  {m['alerts_unjudged']} found alerts {why}.")
    return "\n".join(out)


def measure(before):
    res = {r["id"]: r for r in csv.DictReader(open("results.csv", encoding="utf-8"))}
    lab = {r["id"]: r for r in csv.DictReader(open("labels.csv", encoding="utf-8"))}
    ref = {r["id"]: r for r in csv.DictReader(open(before, encoding="utf-8"))} if before else res

    m = dict(tp=0, fp=0, fn=0, alerts_judged=0, alerts_unjudged=0, all_ok=0,
             service_ok=0, price_ok=0, date_ok=0, rules_tp=0, rules_flagged=0)
    days = []
    for i, l in lab.items():
        if i not in res or l["truth"] not in ("yes", "no"):
            continue
        r, true = res[i], l["truth"] == "yes"
        passed = r["passed_filter"].lower() == "true"
        pred = passed and r["is_subscription_related"].lower() == "true"
        m["rules_flagged"] += passed
        m["rules_tp"] += passed and true
        try:
            days.append(date.fromisoformat(r["email_date"][:10]))
        except ValueError:
            pass
        if pred and not true:
            m["fp"] += 1
        elif not pred and true:
            m["fn"] += 1
        elif pred and true:
            m["tp"] += 1
            o = ref.get(i, r)
            # reference service: the labelled name ("ok" = the old answer, "wrong" = name in quotes in the note)
            name = re.search(r'"(.+?)"', l.get("note", ""))
            ref_service = o["service"] if l["service_ok"] == "ok" else (name.group(1) if name else None)
            s = None if l["service_ok"] not in ("ok", "wrong", "n/a") else (
                l["service_ok"] == "n/a" and not r["service"] or bool(ref_service) and same_product(r["service"], ref_service))
            if before:  # dev re-run: compare with the value verified in the labelled run
                p = None if l["price_ok"] not in ("ok", "wrong", "n/a") else (
                    num(r["price"]) == num(o["price"]) if l["price_ok"] == "ok" else
                    (not r["price"] if l["price_ok"] == "n/a" else None))
                dt = None if l["date_ok"] not in ("ok", "wrong", "n/a") else (
                    r["charge_date"] == o["charge_date"] if l["date_ok"] == "ok" else
                    (not r["charge_date"] if l["date_ok"] == "n/a" else None))
            else:
                p = None if l["price_ok"] not in ("ok", "wrong", "n/a") else l["price_ok"] != "wrong"
                dt = None if l["date_ok"] not in ("ok", "wrong", "n/a") else l["date_ok"] != "wrong"
            if None in (s, p, dt):
                m["alerts_unjudged"] += 1
                continue
            m["alerts_judged"] += 1
            m["service_ok"] += s
            m["price_ok"] += p
            m["date_ok"] += dt
            m["all_ok"] += s and p and dt
    if days:
        m["months"] = round(((max(days) - min(days)).days + 1) / 30.44, 1)
    if os.path.exists("run_log.json"):
        u = json.load(open("run_log.json")).get("usage", {})
        m["tokens"] = u.get("prompt_tokens", 0) + u.get("completion_tokens", 0)
    m["dev"] = bool(before)
    return {k: int(v) if isinstance(v, bool) else v for k, v in m.items()}


ap = argparse.ArgumentParser()
ap.add_argument("--before", help="dev inbox: results file of the labelled A6 run (results_a6.csv)")
ap.add_argument("--pool", nargs="+", help="a7_metrics.json files to add up (held-out inboxes)")
args = ap.parse_args()

if args.pool:
    parts = [json.load(open(f)) for f in args.pool]
    m = {k: sum(p.get(k, 0) for p in parts) for k in parts[0] if k not in ("months", "tokens", "dev")}
    print(report(m, f"pooled over {len(parts)} inboxes ({', '.join(args.pool)})"))
else:
    m = measure(args.before)
    title = "dev inbox, re-run vs A6 labels" if args.before else "labelled inbox"
    print(report(m, title))
    json.dump(m, open("a7_metrics.json", "w"), indent=1)
    print("\nSaved a7_metrics.json (counts only, safe to share).")
