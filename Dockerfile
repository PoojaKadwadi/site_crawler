# SiteCrawler server image: Python app + Playwright Chromium (rendering, screenshots, mobile checks)
# + Node.js with Lighthouse, axe-core and the English word list (local speed test, accessibility, spell check).
FROM node:22-bookworm-slim AS node

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN pip install --no-cache-dir "playwright>=1.44" "pypdf>=4.0" \
 && python -m playwright install --with-deps chromium \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . /app
# Lighthouse + axe-core + word list into /app/tools, using SiteCrawler's own installer
RUN python deploy/install_tools.py \
 && useradd --create-home --uid 10001 sitecrawler \
 && mkdir -p /data && chown -R sitecrawler:sitecrawler /data /app
USER sitecrawler
VOLUME ["/data"]
EXPOSE 8765
HEALTHCHECK --interval=60s --timeout=5s --start-period=20s CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:8765/api/session', timeout=4); sys.exit(0)"
CMD ["python", "sitecrawler.py", "--host", "0.0.0.0", "--port", "8765", "--no-browser", "--db", "/data/sitecrawler.db"]
