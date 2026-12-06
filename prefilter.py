"""
prefilter.py - decides which emails are sent to the LLM. Owner: Era.

pipeline.py uses this file automatically when it is in the same folder
(the run prints "filter: prefilter.py sha1:..."). Delete or rename it to go back to the default filter.

decide(email, keyword_match) gets:
  email          a dict with "subject", "text", "domain" (sender domain) and "date"
  keyword_match  True if the default keyword list already matched (trial, subscription, abbonamento...)
and returns True (send to the LLM) or False (skip: the email never leaves the computer).

Rules of thumb, so the filter generalises to inboxes we have not seen:
  - write rules for TYPES of email (payment failures, replies between people), never for one sender
  - every rule must appear in errors from at least 2 inboxes, or be one you would write without our data
  - each rule gets a one-line comment: what it fixes and in which error report it showed up
After any change: run the pipeline and error_analysis.py --before on all dev inboxes (no recall drop).

explain(email, keyword_match) returns the rule that decided ("keyword", "no_keyword",
"extra_term", "personal_thread", "promo"), for error analysis. Run `python prefilter.py`
for the self-tests (synthetic examples only).
"""

import re

__version__ = "1.1"

# 1) extra words that should LET an email through (e.g. payment problems, cancellations).
#    Several languages, because our inboxes are not all in the same language.
#    Rule type you would write without our data; seen in Era's A6 run: all 9 misses were
#    payment-failure emails ("We can't process your payment") with no keyword at all.
#    Specific phrases only: a lone word like "payment" would let every shop receipt through.
EXTRA_TERMS = re.compile(
    r"("
    # EN
    r"(can['’]?t|cannot|could ?n['’]?o?t|unable to) (process|collect|charge|complete|take)\w* (your |the )?(\w+ )?payment"
    r"|payment (has )?(failed|declined|was declined|did ?n['’]?t go through|unsuccessful|issue|problem)"
    r"|(failed|declined|unsuccessful) payment"
    r"|(trouble|problem|issue) (collecting|processing|with) (your |the )?(\w+ )?payment"
    r"|update (your )?(payment|billing) (method|details|info\w*)"
    r"|add (a )?(new |different )?payment method"
    r"|card (was |has been )?declined"
    # IT
    r"|pagamento (non (è )?riuscito|rifiutato|non andato a buon fine)|impossibile (elaborare|addebitare)"
    r"|aggiorna (il )?(tuo )?metodo di pagamento"
    # FR
    r"|(échec|echec) (du|de) (votre )?paiement|paiement (refusé|refuse|a échoué|a echoue)"
    r"|mettre à jour (votre )?(moyen|mode) de paiement"
    # DE
    r"|zahlung (ist )?(fehlgeschlagen|abgelehnt|nicht möglich)|zahlungsmethode aktualisieren|zahlungsproblem"
    # ES / PT
    r"|pago (rechazado|fallido|no se pudo)|no (hemos )?pod(ido|emos) procesar (tu |su )?pago"
    r"|pagamento (recusado|falhou)"
    r")",
    re.I,
)

# 2) patterns that should BLOCK an email even if a keyword matched.
#    Replies/forwards between people, sent from personal domains.
#    Seen in 2 inboxes: Lucrezia's report 14 false alarms in personal threads, Chen's 6.
#    Known cost: one true subscription in Lucrezia's dev set was a reply (a refund complaint).
PERSONAL_DOMAINS = {"gmail.com", "me.com", "icloud.com", "outlook.com", "hotmail.com", "yahoo.com"}
REPLY_SUBJECT = re.compile(r"^\s*(re|r|fwd|fw|i|aw|tr)\s*:", re.I)
BLOCK_PERSONAL_THREADS = True

# 3) pure promotions: 3+ shop/marketing calls to action and NO sign that the email is about
#    the recipient's own plan. Seen in all 3 inboxes: "marketing or other" false alarms
#    Lucrezia 10, Chen 29, Era 7 of 7 (restaurant promos with an "Uber One member" footer).
BLOCK_PROMOS = True
PROMO_MIN_HITS = 3
PROMO_CTA = re.compile(
    r"order now|shop now|buy now|book now|claim (your )?(offer|discount|deal)"
    r"|\d{1,3} ?% off|\d{1,3} ?% de (descuento|réduction)|\d{1,3} ?% (sconto|rabatt)"
    r"|promo(tion)? code|use code|coupon|buy 1,? get 1|buy one,? get one|2[- ]for[- ]1"
    r"|limited[- ]time offer|deal of the|free delivery|delivery fee"
    r"|restaurants? (near you|you haven['’]?t tried)|trending restaurants|popular (items|restaurants)",
    re.I,
)
# Signals that the email is about the recipient's OWN plan: one is enough to keep it.
# Looked for in the subject and the TOP of the body only, because marketing emails end with
# legal footers ("we may charge you before your auto-renewal date", "...the market you're in")
# that would make every promo look like a plan notice. "member" alone is not a signal.
LIFECYCLE_WINDOW = 800  # characters of body text
LIFECYCLE = re.compile(
    r"(your )?(free )?trial (ends|ending|expires|is ending|will end|has ended|period)"
    r"|(will |to )?(auto[- ]?)?renew(s|ed|al)? (on|automatically|date)|next (billing|charge|payment|renewal)"
    r"|(you['’]?ve been|you were|we['’]?ve|we have|has been) (charged|billed)|amount (charged|due)"
    r"|(receipt|invoice) for your (subscription|membership|plan)"
    r"|(membership|subscription|plan) (has been |is |was )?(paused|cancel+ed|activated|started|renewed|expired|ending|ended|resumed|confirmed|changed|updated)"
    r"|(welcome to|you['’]?re in!|thanks for (joining|subscribing)|your (new )?(membership|subscription|plan) (starts|is active))"
    r"|resume your (membership|subscription|plan)|(benefits|membership) (are |is )?(still )?paused"
    r"|price (change|increase|update)|(new|updated) price|changes to your (\w+ )?(subscription|plan|membership)"
    r"|cancel (any ?time|your (subscription|membership|plan|trial))",
    re.I,
)


def _is_promo(subject, text):
    head = subject + "\n" + text[:LIFECYCLE_WINDOW]
    if LIFECYCLE.search(head) or EXTRA_TERMS.search(subject + "\n" + text):
        return False
    return len(PROMO_CTA.findall(subject + "\n" + text)) >= PROMO_MIN_HITS


def explain(email, keyword_match):
    subject, text = email.get("subject", "") or "", email.get("text", "") or ""
    domain = (email.get("domain", "") or "").lower()

    if BLOCK_PERSONAL_THREADS and domain in PERSONAL_DOMAINS and REPLY_SUBJECT.match(subject):
        return "personal_thread"
    if keyword_match:
        if BLOCK_PROMOS and _is_promo(subject, text):
            return "promo"
        return "keyword"
    if EXTRA_TERMS.search(subject + "\n" + text):
        return "extra_term"
    return "no_keyword"


def decide(email, keyword_match):
    return explain(email, keyword_match) in ("keyword", "extra_term")


# ---------- self-tests (synthetic examples, no real email content) ----------
if __name__ == "__main__":
    def E(subject, text, domain="service.example"):
        return {"subject": subject, "text": text, "domain": domain, "date": "2026-12-01"}

    cases = [
        (E("We can't process your payment", "Trouble collecting your Premium payment. Update details."), False, "extra_term"),
        (E("Action required", "Your card was declined. Please update your payment method."), False, "extra_term"),
        (E("Pagamento non riuscito", "Aggiorna il tuo metodo di pagamento."), False, "extra_term"),
        (E("Your receipt", "Thanks for your order. Total CHF 31.38. Payment method: Visa."), False, "no_keyword"),
        (E("Back to what you know", "Order now CHF0 Delivery Fee. Order now. Order now. Thanks for being an X One member!"), True, "promo"),
        (E("Save 50% on your next ride", "50% off. Use code RIDE. Book now. Limited-time offer. membership"), True, "promo"),
        (E("Restaurants near you", "Order now. Order now. CHF 0 Delivery Fee. " + "x" * 900 +
           " We may charge you before your auto-renewal date. Taxes depend on the market you're in."), True, "promo"),
        (E("Welcome to X One", "Welcome to X One! Your membership is active. CHF 14.90/month, renews on 24 Oct. Order now 50% off."), True, "keyword"),
        (E("Your membership has been paused", "Order now. 20% off. Use code. Add a different payment method."), True, "keyword"),
        (E("Your trial ends in 3 days", "Your free trial ends on 12 Dec. You will be charged EUR 9.99."), True, "keyword"),
        (E("Join X One", "Start your free trial today. Cancel anytime. 50% off. Order now. Promo code."), True, "keyword"),
        (E("Re: my subscription", "Shall we split the family plan subscription?", "gmail.com"), True, "personal_thread"),
        (E("Re: your subscription refund", "We processed your refund.", "support.service.example"), True, "keyword"),
        (E("", ""), False, "no_keyword"),
    ]
    fails = 0
    for em, kw, exp in cases:
        got = explain(em, kw)
        ok = got == exp and decide(em, kw) == (exp in ("keyword", "extra_term"))
        fails += not ok
        print(("ok  " if ok else "FAIL"), repr(em["subject"])[:40].ljust(40), got)
    print(f"\n{len(cases) - fails}/{len(cases)} passed")
    raise SystemExit(1 if fails else 0)
