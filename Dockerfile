# SiteCrawler server image: Python app + Playwright Chromium (rendering, screenshots, mobile checks)
# + Node.js with Lighthouse, axe-core and the English word list (local speed test, accessibility, spell check).
FROM node:22-bookworm-slim AS node

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
# libatomic1: needed by the Node.js bundled inside Playwright (and by Node 22); the slim image leaves it out
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 \
 && pip install --no-cache-dir --root-user-action=ignore "playwright>=1.44" "pypdf>=4.0" \
 && python -m playwright install --with-deps chromium \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . /app
# Lighthouse + axe-core + word list into /app/tools, using SiteCrawler's own installer
RUN python deploy/install_tools.py \
 && useradd --create-home --uid 10001 sitecrawler \
 && mkdir -p /data && chown -R sitecrawler:sitecrawler /data /app
USER sitecrawler
# No VOLUME line: Railway rejects it ("Dockerfile failed validation"). Docker Compose mounts /data itself,
# and on Railway you attach a volume at /data in the dashboard.
EXPOSE 8765
HEALTHCHECK --interval=60s --timeout=5s --start-period=20s CMD python -c "import urllib.request,sys; import os; urllib.request.urlopen('http://127.0.0.1:%s/api/session' % os.environ.get('PORT', '8765'), timeout=4); sys.exit(0)"
# The port comes from $PORT when the host sets one (Railway does), otherwise 8765
CMD ["python", "sitecrawler.py", "--host", "0.0.0.0", "--no-browser", "--db", "/data/sitecrawler.db"]
