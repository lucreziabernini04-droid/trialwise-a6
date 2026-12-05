"""
gmail_reader.py - read-only Gmail access for the Trialwise demo (Era, A7)

First and only new step before the frozen pipeline:
    Gmail sign-in -> fetch billing-like emails (this file)
    -> prefilter.py -> privacy.py -> pipeline.py -> names.py -> screens

* Scope: gmail.readonly (the app can never send, delete or change mail).
* DEMO FENCE: the app only ever reads emails carrying the label "trialwise-demo"
  (the synthetic ones). Every message is checked again for that label before it is
  used, so a real email in the same account can never reach the pipeline or the screen.
* Emails are turned into exactly the same dicts as pipeline.read_mbox(),
  using the pipeline's own get_text(), so the app feeds the frozen pipeline
  the same input as an .mbox export would.
* Tokens stay on this laptop (token_*.json, git-ignored).

Commands:
    python gmail_reader.py test        sign in, fetch the demo label, print subjects only
    python gmail_reader.py load-demo   put demo/demo.mbox under the trialwise-demo label
                                       (separate insert/labels permission, dropped right after)

Needs credentials.json (OAuth client, type "Desktop app") in this folder:
see SETUP_GOOGLE.md.
"""
import base64
import hashlib
import mailbox
import os
import sys
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr, parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS = os.path.join(HERE, "credentials.json")
SCOPE_READ = ["https://www.googleapis.com/auth/gmail.readonly"]
SCOPE_INSERT = ["https://www.googleapis.com/auth/gmail.insert",   # load-demo only
                "https://www.googleapis.com/auth/gmail.labels"]   # to create the demo label

DEMO_LABEL = os.environ.get("TRIALWISE_DEMO_LABEL", "trialwise-demo")

# For a real (non-demo) inbox later: "billing-like", broad on purpose (the pipeline's keyword
# filter + prefilter decide later), never social mail, chats or sent mail. NOT used in the demo.
BILLING_QUERY = (
    '(trial OR "free trial" OR subscription OR renew OR renews OR renewal OR membership OR billing '
    'OR receipt OR invoice OR payment OR charged OR "price change" OR cancelled OR canceled) '
    "-in:sent -in:chats -category:social newer_than:1y"
)


def _get_text(msg):
    """Use the frozen pipeline's own text extraction when available."""
    try:
        sys.path.insert(0, os.path.dirname(HERE))
        from pipeline import get_text  # frozen pipeline
        return get_text(msg)
    except Exception:  # fallback for a quick test without the pipeline
        part = msg.get_body(preferencelist=("plain", "html"))
        return part.get_content() if part else ""


def _service(scopes, token_name):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    token_path = os.path.join(HERE, token_name)
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, scopes)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS):
                sys.exit("credentials.json not found: follow SETUP_GOOGLE.md step 3.")
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS, scopes)
            creds = flow.run_local_server(port=0, prompt="consent")  # opens Google's sign-in page
        with open(token_path, "w") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def sign_in():
    """Opens the Google consent screen (first time) and returns a read-only Gmail client."""
    return _service(SCOPE_READ, "token_read.json")


def signed_in():
    return os.path.exists(os.path.join(HERE, "token_read.json"))


def sign_out():
    p = os.path.join(HERE, "token_read.json")
    if os.path.exists(p):
        os.remove(p)


def account_email(svc):
    return svc.users().getProfile(userId="me").execute().get("emailAddress", "")


def _pipeline():
    try:
        sys.path.insert(0, os.path.dirname(HERE))  # repo root (pipeline.py)
        sys.path.insert(0, HERE)
        import pipeline
        return pipeline
    except Exception:
        return None


def to_email_dict(raw_bytes):
    """Uses the frozen pipeline's own email_from_bytes() so the app feeds it exactly what an .mbox would."""
    p = _pipeline()
    if p is not None and hasattr(p, "email_from_bytes"):
        return p.email_from_bytes(raw_bytes)
    # fallback for a quick test without the pipeline: same keys and same id scheme
    msg = BytesParser(policy=policy.default).parsebytes(raw_bytes)
    raw_id = str(msg.get("Message-ID", "")) + str(msg.get("Date", ""))
    sender = parseaddr(str(msg.get("From", "")))[1]
    try:
        d = parsedate_to_datetime(str(msg.get("Date"))).date().isoformat()
    except Exception:
        d = ""
    return {
        "id": hashlib.sha1(raw_id.encode()).hexdigest()[:10],
        "domain": sender.split("@")[-1].lower() if "@" in sender else "",
        "date": d,
        "subject": str(msg.get("Subject", "") or ""),
        "text": _get_text(msg),
    }


def demo_label_id(svc):
    for lab in svc.users().labels().list(userId="me").execute().get("labels", []):
        if lab.get("name") == DEMO_LABEL:
            return lab["id"]
    return None


def fetch_billing_emails(svc, query=None, limit=300, progress=None):
    """Demo: only emails with the trialwise-demo label. Returns [] if the label doesn't exist."""
    label_id = demo_label_id(svc)
    if label_id is None:
        raise RuntimeError(f"No '{DEMO_LABEL}' label in this account: run 'python demo/gmail_reader.py load-demo' first.")
    query = query or f"label:{DEMO_LABEL}"
    ids, page = [], None
    while len(ids) < limit:
        r = svc.users().messages().list(userId="me", q=query, labelIds=[label_id], pageToken=page,
                                        maxResults=min(100, limit - len(ids))).execute()
        ids += [m["id"] for m in r.get("messages", [])]
        page = r.get("nextPageToken")
        if not page:
            break
    emails = []
    for i, mid in enumerate(ids, 1):
        m = svc.users().messages().get(userId="me", id=mid, format="raw").execute()
        if label_id not in m.get("labelIds", []):  # second fence: never use an unlabelled email
            continue
        emails.append(to_email_dict(base64.urlsafe_b64decode(m["raw"])))
        if progress:
            progress(i, len(ids))
    return emails


def emails_from_mbox(path):
    """Offline backup: the same synthetic emails from demo.mbox, read by the pipeline's own read_mbox()."""
    p = _pipeline()
    if p is not None and hasattr(p, "read_mbox"):
        return list(p.read_mbox(path))
    out = []
    for msg in mailbox.mbox(path, factory=lambda f: BytesParser(policy=policy.default).parse(f)):
        if msg is not None:
            out.append(to_email_dict(bytes(msg)))
    return out


def load_demo(mbox_path=os.path.join(HERE, "demo.mbox")):
    """Insert the synthetic emails ONLY under the trialwise-demo label (not the inbox), keeping their fake senders."""
    svc = _service(SCOPE_INSERT, "token_insert.json")
    label_id = demo_label_id(svc) or svc.users().labels().create(userId="me", body={
        "name": DEMO_LABEL, "labelListVisibility": "labelShow", "messageListVisibility": "show"}).execute()["id"]
    n = 0
    for msg in mailbox.mbox(mbox_path, factory=lambda f: BytesParser(policy=policy.default).parse(f)):
        raw = base64.urlsafe_b64encode(bytes(msg)).decode()
        svc.users().messages().insert(userId="me", internalDateSource="dateHeader",
                                      body={"raw": raw, "labelIds": [label_id]}).execute()
        n += 1
    os.remove(os.path.join(HERE, "token_insert.json"))  # drop the write permission right away
    print(f"{n} synthetic emails inserted under the '{DEMO_LABEL}' label (not in the inbox).")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    if cmd == "load-demo":
        load_demo()
    elif cmd == "test":
        svc = sign_in()
        em = fetch_billing_emails(svc, limit=50)
        print(f"{len(em)} emails with the '{DEMO_LABEL}' label:")
        for e in em:
            print(" ", e["date"], e["domain"], "|", e["subject"][:70])
    else:
        sys.exit(__doc__)
