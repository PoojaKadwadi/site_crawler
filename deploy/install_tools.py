"""Build step: install Lighthouse, axe-core and the English word list with SiteCrawler's installer, and fail loudly if it doesn't work."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from seo import lighthouse as lh  # noqa: E402

lh.install_async()
for _ in range(600):
    st = lh.status()["install"]
    if st["state"] != "running":
        break
    time.sleep(1)
s = lh.status()
print(st.get("log") or st.get("error"))
if not (s.get("lighthouse") and s.get("axe") and s.get("dictionary")):
    sys.exit(f"Tool install failed: {s}")
