"""
names.py - turns a service name into a comparison key, so that "Apple iCloud+", "iCloud"
and "iCloud+" count as the same product (in the app and in the evaluation).

    service_key("Apple iCloud+")          -> "icloud"
    service_key("CapCut - Video Editor")  -> "capcut"
    service_key("Goodnotes 6")            -> "goodnotes"
    same_product("Claude", "Claude Pro")  -> True   (plan names are ignored)
    same_product("Apple", "Goodnotes")    -> False  (store instead of product = wrong)
"""

import re
import unicodedata

# companies that put their name in front of the product ("Apple iCloud+", "Google AI Pro")
VENDOR_PREFIXES = ("apple", "google", "microsoft", "amazon", "adobe")
# stores, payment channels and processors: never a valid product name on their own
NOT_A_PRODUCT = {"apple", "appstore", "itunes", "google", "googleplay", "paypal", "stripe",
                 "klarna", "twint", "applepay", "googlepay"}
PLAN_WORDS = r"(?:pro|plus|premium|basic|essential|standard|family|student|gold|annual|annuale|monthly)"


def service_key(name) -> str:
    if not isinstance(name, str) or not name.strip():
        return ""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.split(r"\s[-–:|]\s", s)[0]                       # "capcut - video editor" -> "capcut"
    s = re.sub(r"\b(s\.?p\.?a|s\.?r\.?l|ag|sa|gmbh|inc|ltd|llc)\.?$", "", s.strip())
    words = s.split()
    if len(words) > 1 and words[0] in VENDOR_PREFIXES:
        words = words[1:]                                    # "apple icloud+" -> "icloud+"
    s = " ".join(words)
    s = re.sub(rf"(\s+{PLAN_WORDS})+$", "", s)               # "claude pro" -> "claude"
    s = re.sub(r"\s+\d+(\.\d+)?$", "", s)                    # "goodnotes 6" -> "goodnotes"
    return re.sub(r"[^a-z0-9]", "", s)                       # drop spaces, "+", ".", "-"


def is_store(name) -> bool:
    """True for stores and payment channels ("Apple", "App Store", "Google Play", "PayPal")."""
    if not isinstance(name, str):
        return False
    full = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower())
    return full in NOT_A_PRODUCT or service_key(name) in NOT_A_PRODUCT


def same_product(predicted, truth) -> bool:
    """True if both names point to the same product. One may be a longer form of the other
    ("atm" / "atm milano", "mypass" / "mypass ski"), but a store or payment channel never matches."""
    a, b = service_key(predicted), service_key(truth)
    if not a or not b or is_store(predicted):
        return False
    return a == b or a.startswith(b) or b.startswith(a)
