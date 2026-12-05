#!/bin/bash
# Trialwise demo launcher: double-click in Finder.
cd "$(dirname "$0")/.." || exit 1
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -c "import googleapiclient, google_auth_oauthlib, streamlit" 2>/dev/null || \
  python -m pip install -q -r requirements.txt -r demo/requirements-demo.txt
[ -f demo/demo.mbox ] || python demo/make_demo.py
(sleep 4; open http://localhost:8502) &
streamlit run demo/demo_app.py --server.address localhost --server.port 8502 \
  --server.headless true --browser.gatherUsageStats false
