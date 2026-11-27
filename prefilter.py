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
"""

import re

# 1) extra words that should LET an email through (e.g. payment problems, cancellations).
#    Several languages, because our inboxes are not all in the same language.
#    Example: "payment failed", "pagamento non riuscito", "échec du paiement", "zahlung fehlgeschlagen"
EXTRA_TERMS = re.compile(
    r"\b("
    r"payment failed"  # EXAMPLE: replace / extend with the terms from the error reports
    r")\b",
    re.I,
)

# 2) patterns that should BLOCK an email even if a keyword matched.
#    Example idea: replies/forwards between people ("Re:", "Fwd:") sent from personal domains.
#    Careful: one true subscription in the dev set was a reply (a refund complaint): check the cost.
PERSONAL_DOMAINS = {"gmail.com", "me.com", "icloud.com", "outlook.com", "hotmail.com", "yahoo.com"}
REPLY_SUBJECT = re.compile(r"^\s*(re|r|fwd|fw|i|aw|tr)\s*:", re.I)
BLOCK_PERSONAL_THREADS = False  # EXAMPLE: switch on only if the error reports support it


def decide(email, keyword_match):
    subject, text, domain = email.get("subject", ""), email.get("text", ""), email.get("domain", "")

    if BLOCK_PERSONAL_THREADS and domain in PERSONAL_DOMAINS and REPLY_SUBJECT.match(subject):
        return False

    if keyword_match:
        return True
    return bool(EXTRA_TERMS.search(subject + "\n" + text))
