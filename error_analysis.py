"""
error_analysis.py - groups the labelled errors into categories, for the failure analysis.

Usage (in the folder with results.csv, labels.csv and sent_preview.jsonl):

  1) on the A6 results, as they are now:
        python error_analysis.py
  2) after re-running the pipeline with the new prompt/filter, WITHOUT labelling again:
        cp results.csv results_a6.csv        # do this BEFORE re-running the pipeline
        python pipeline.py your.mbox --fresh
        python error_analysis.py --before results_a6.csv
     The correct answers are taken from your A6 labels (the right name you wrote in the note,
     or the old value when you marked it "ok"), so the new run is scored automatically.

Writes error_analysis.md: counts and service names, no email text.
It names your subscriptions, so read it before sharing it with the team.

Service names are scored two ways:
  strict  = exactly the labelled name (e.g. "iCloud" for "iCloud+" is wrong)
  product = right product, ignoring company prefix, plan and version (see names.py)
"""

import argparse
import json
import math
import os
import re

import pandas as pd

from names import NOT_A_PRODUCT, same_product, service_key


def wilson(k, n, z=1.96):
    if not n:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def fmt(k, n):
    p, lo, hi = wilson(k, n)
    return f"{k}/{n} = {p:.0%} (95% CI {lo:.0%}–{hi:.0%})" if n else "–"


def as_num(x):
    try:
        return round(float(str(x).replace(",", ".")), 2)
    except ValueError:
        return None


ap = argparse.ArgumentParser()
ap.add_argument("--before", help="results file of the run you labelled (e.g. results_a6.csv)")
args = ap.parse_args()

res = pd.read_csv("results.csv", dtype=str).fillna("")
lab = pd.read_csv("labels.csv", dtype=str).fillna("")
d = res.merge(lab, on="id", how="inner")
texts = {}
if os.path.exists("sent_preview.jsonl"):
    for line in open("sent_preview.jsonl", encoding="utf-8"):
        j = json.loads(line)
        texts[j["id"]] = re.sub(r"[^a-z0-9]", "", (j.get("subject", "") + j.get("text", "")).lower())

# ---------- reference answers (what the right service / price / date is) ----------
old = pd.read_csv(args.before, dtype=str).fillna("") if args.before else res
ref = old.merge(lab, on="id")
note_name = ref["note"].str.extract(r'"(.+?)"')[0]
ref["ref_service"] = None
ref.loc[ref["service_ok"] == "ok", "ref_service"] = ref["service"]
ref.loc[ref["service_ok"] == "wrong", "ref_service"] = note_name
ref["ref_price"] = ref["price"].where(ref["price_ok"] == "ok")
ref["ref_date"] = ref["charge_date"].where(ref["date_ok"] == "ok")
d = d.merge(ref[["id", "ref_service", "ref_price", "ref_date"]], on="id", how="left")

d["pred"] = d["is_subscription_related"].str.lower().eq("true") & d["passed_filter"].str.lower().eq("true")
tp = d[d["pred"] & (d["truth"] == "yes")]  # fields are scored only on emails the system found correctly

# ---------- service name ----------
judged = tp[tp["ref_service"].notna()].copy()
judged["strict_ok"] = judged["service"].str.strip().str.lower() == judged["ref_service"].str.strip().str.lower()
wrong = judged[~judged["strict_ok"]].copy()


def category(r):
    if same_product(r["service"], r["ref_service"]):
        return "A. right product, different wording (prefix, plan, version)"
    key = service_key(r["ref_service"])
    if service_key(r["service"]) in NOT_A_PRODUCT or (key and key in texts.get(r["id"], "")):
        return "B. wrong name although the product WAS in the email (e.g. store / payment channel)"
    return "C. only the merchant or operator is named (product NOT in the email)"


wrong["category"] = wrong.apply(category, axis=1) if len(wrong) else []
strict_ok = int(judged["strict_ok"].sum())
product_ok = strict_ok + int(wrong["category"].astype(str).str.startswith("A.").sum())

title = f"# Error analysis — {'re-run scored against ' + args.before if args.before else 'labelled run'}"
lines = [title, "",
         f"Labelled emails: {len(d[d['truth'].isin(['yes', 'no'])])}", "",
         "## Service name", "",
         f"- strict (exact labelled name): {fmt(strict_ok, len(judged))}",
         f"- right product: {fmt(product_ok, len(judged))}", ""]
if len(wrong):
    lines += ["| Error category | Count | Examples (predicted → correct) |", "|---|---|---|"]
    for cat, g in wrong.groupby("category"):
        ex = g.groupby(["service", "ref_service"]).size().sort_values(ascending=False).head(4)
        exs = "; ".join(f"{a or '(empty)'} → {b} ×{n}" for (a, b), n in ex.items())
        lines.append(f"| {cat} | {len(g)} | {exs} |")
missing = len(tp) - len(judged)
if missing:
    lines.append(f"\n{missing} correctly found emails have no reference name (not judged before, "
                 "or no name in quotes in the note): they are left out.")

# ---------- detection ----------
fp = d[d["pred"] & (d["truth"] == "no")]
fn = d[~d["pred"] & (d["truth"] == "yes")]
n_tp = len(tp)
is_thread = fp["subject_clean"].str.match(r"(?i)\s*(re|r|fwd|fw|i|aw|tr)\s*:") | \
    fp["sender_domain"].isin(["gmail.com", "me.com", "icloud.com", "outlook.com", "hotmail.com"])
lines += ["", "## Detection", "",
          f"- recall: {fmt(n_tp, n_tp + len(fn))}",
          f"- precision: {fmt(n_tp, n_tp + len(fp))}",
          f"- false alarms: {len(fp)} — of which {int(is_thread.sum())} in personal email threads "
          f"(replies/forwards), {len(fp) - int(is_thread.sum())} marketing or other",
          f"- missed: {len(fn)} — of which {int((fn['passed_filter'].str.lower() != 'true').sum())} "
          "dropped by the keyword filter (never reached the model)"]

# ---------- price / date ----------
lines += ["", "## Price and charge date", ""]
for col, ref_col, name in [("price", "ref_price", "Price"), ("charge_date", "ref_date", "Charge date")]:
    if not args.before:  # labelled run: use the ok/wrong labels directly
        lj = tp[tp[f"{col.split('_')[-1]}_ok"].isin(["ok", "wrong"])][f"{col.split('_')[-1]}_ok"]
        lines.append(f"- {name} correct: {fmt(int((lj == 'ok').sum()), len(lj))}")
        continue
    # re-run: compare with the values verified as correct in the labelled run
    j = tp[tp[ref_col].notna() & (tp[ref_col] != "")]
    same = j[col] == j[ref_col] if col == "charge_date" else j[col].map(as_num) == j[ref_col].map(as_num)
    lines.append(f"- {name} same as the verified value: {fmt(int(same.sum()), len(j))}")
    if args.before and (~same).sum():
        lines.append(f"  - {int((~same).sum())} changed since the labelled run: check them in the app")

open("error_analysis.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
