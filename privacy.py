"""
privacy.py - removes sensitive data from an email BEFORE anything leaves the computer.

What gets replaced (each with a placeholder like [LINK], [NUMBER], ...):
  - links (they often contain tracking tokens and personal IDs)
  - email addresses
  - IBAN / bank account numbers
  - phone numbers
  - card numbers and any number with 9+ digits (spaces or dashes allowed)
  - any number with 5+ digits (contract, order, customer, invoice numbers)
  - codes mixing letters and digits, 6+ characters (order IDs, licence keys)
  - the name after a greeting ("Ciao Lucrezia" -> "Ciao [NAME]")
  - your own names, listed in .env as MY_NAMES
  - address lines ("Billed to ...", "Via ..., 12", "Rue ...")

What is kept: words, prices (e.g. 14.90, 12,99 EUR), dates and years (e.g. 2026, 23/11/2026),
because they are exactly what the model must read.
"""

import re

PATTERNS = [
    # order matters: links and emails first, because they contain numbers and names
    ("LINK", re.compile(r"(?:https?://|www\.)\S+", re.I)),
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?\b")),
    ("PHONE", re.compile(r"(?<![\w+])(?:\+|00)\d[\d\s().-]{6,}\d")),
    ("CARD", re.compile(r"(?i)\b(?:card|carta|carte|karte|visa|mastercard|amex)\b[^.\n\d]{0,25}\d{4}\b")),
    # IDs made of hex/alphanumeric groups joined by dashes (UUIDs, file names)
    ("CODE", re.compile(r"\b[0-9a-fA-F]{4,}(?:-[0-9a-fA-F]{4,}){2,}\b")),
    # whatever follows "#" if it contains a digit ("#A1234")
    ("NUMBER", re.compile(r"(?<=#)\s?[A-Za-z0-9]*\d[A-Za-z0-9-]*")),
    # numbers in dash-separated groups, e.g. "1561-0438" (dates like 2026-11-04 are kept)
    ("NUMBER", re.compile(r"\b(?!\d{4}-\d{2}-\d{2}\b)\d{3,}(?:-\d{3,})+\b")),
    ("NUMBER", re.compile(r"\d(?:[\s-]?\d){8,}")),            # cards, accounts, local phones
    ("NUMBER", re.compile(r"\b\d{5,}\b")),                    # contract / order / customer numbers
    ("CODE", re.compile(r"\b(?=[A-Za-z0-9]*\d)(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]{6,}\b")),
]

ADDRESS_LINE = re.compile(
    r"(?im)^\s*(?:billed to|bill to|billing address|shipping address|fatturato a|"
    r"indirizzo(?: di fatturazione)?|adresse(?: de facturation)?|rechnungsadresse)\b.*$"
)
STREET = re.compile(
    r"(?i)\b(?:via|viale|piazza|corso|vicolo|rue|avenue|av\.|chemin|route|boulevard|"
    r"strasse|straße|gasse|street|road|lane)\s+[^\n,;]{2,40}?,?\s*\d{1,4}[a-z]?\b"
)
POSTCODE = re.compile(
    # postal code + town, e.g. "1020 Renens", "CH-1015 Lausanne", "20100 Milano", "75008 Paris".
    # Years such as "2026 Apple" are not touched (codes 2000-2039 are skipped on purpose).
    # Towns may be written in capitals ("1020 RENENS VD"); currency codes ("1020 CHF") are kept.
    r"\b(?:CH|I|F|D|IT|FR|DE)?-?(?!20[0-3]\d\b)\d{4,5}\s+(?!(?:CHF|EUR|USD|GBP|EURO|Fr)\b)"
    r"[A-ZÀ-Ý][A-Za-zÀ-ÿ'’-]{2,}(?:[\s-]+[A-ZÀ-Ý][A-Za-zÀ-ÿ'’-]{1,})?"
)
NUMBER_LABEL = re.compile(
    # whatever follows "n.", "nr", "no.", "N°", "numero", "number"... if it contains a digit
    r"(?i)\b(n\.|nr\.?|no\.|n°|nº|num\.|numero|number|nummer|numéro)(\s*)([A-Za-z0-9]*\d[A-Za-z0-9./-]*)"
)
GREETING = re.compile(
    r"\b(Ciao|Gentile|Caro|Cara|Salve|Dear|Hi|Hello|Hey|Bonjour|Bonsoir|Cher|Chère|"
    r"Hallo|Liebe|Lieber|Guten Tag)(\s*,?\s+)([A-ZÀ-Ý][\w'’-]+(?:\s+[A-ZÀ-Ý][\w'’-]+)?)"
)
# a person's name: 2-4 capitalised words, also in capitals, with particles (Di, De, Van...)
_PERSON = r"[A-ZÀ-Ý][\w'’-]+(?:\s+(?:[A-ZÀ-Ý][\w'’-]+|di|de|da|del|della|van|von|le|la)){1,3}"
COLLAB_NAME = re.compile(
    # names in collaboration notifications: "SARA ROSSI made updates", "Mario Bianchi ha condiviso"
    rf"\b{_PERSON}(?=\s+(?:made updates|made changes|shared|invited you|invited|commented|mentioned you|"
    r"edited|assigned|replied|added you|ha condiviso|ha modificato|ha commentato|ti ha|vi ha|"
    r"a partagé|vous a|hat geteilt|hat dich))"
)
POSSESSIVE_NAME = re.compile(rf"\b{_PERSON}(?=['’]s\b)")  # "Sara Rossi's Notion"


def redact(text: str, my_names=()) -> tuple[str, dict]:
    """Return (clean_text, counts). counts says how many items of each type were removed."""
    counts: dict[str, int] = {}

    def sub(label, pattern, s, repl=None):
        def _r(m):
            counts[label] = counts.get(label, 0) + 1
            return repl(m) if repl else f"[{label}]"
        return pattern.sub(_r, s)

    text = sub("ADDRESS", ADDRESS_LINE, text)
    text = sub("ADDRESS", STREET, text)
    text = sub("ADDRESS", POSTCODE, text)
    # a town left right after a removed street ("[ADDRESS] Renens VD") goes too
    text = re.sub(r"\[ADDRESS\][ \t,]+[A-ZÀ-Ý][\w'’-]{2,}(?:\s+[A-Z]{2}\b)?", "[ADDRESS]", text)
    text = sub("NUMBER", NUMBER_LABEL, text, lambda m: f"{m.group(1)}{m.group(2)}[NUMBER]")
    for label, pattern in PATTERNS:
        text = sub(label, pattern, text)
    text = sub("NAME", GREETING, text, lambda m: f"{m.group(1)}{m.group(2)}[NAME]")
    text = sub("NAME", COLLAB_NAME, text)
    text = sub("NAME", POSSESSIVE_NAME, text)
    for name in my_names:
        name = name.strip()
        if len(name) >= 2:
            text = sub("NAME", re.compile(rf"\b{re.escape(name)}\b", re.I), text)
    return text, counts


if __name__ == "__main__":
    # quick self-check: python privacy.py
    sample = (
        "Ciao Lucrezia, il tuo abbonamento FITINN n. 59214906 si rinnova il 23/11/2026 a 29,90 EUR.\n"
        "Ordine MVB2GZ9BTV - Documento 658205633476. Carta 4111 1111 1111 1111.\n"
        "IBAN CH93 0076 2011 6238 5295 7, tel. +41 79 123 45 67, mail mario.rossi@gmail.com\n"
        "Fatturato a: Lucrezia Bernini, Via Roma 12, 20100 Milano\n"
        "Gestisci qui: https://example.com/account?id=abc123&user=xyz"
    )
    clean, c = redact(sample, my_names=["Lucrezia", "Bernini"])
    print(clean)
    print(c)
