SITE CRAWLER
============

Requirements: Python 3.8 or newer (no packages to install).

HOW TO RUN
1. Unzip this folder.
2. Open a terminal in the folder:
     Windows:   cd path\to\site-crawler
     Mac/Linux: cd path/to/site-crawler
3. Start it:
     python sitecrawler.py        (or python3 / py)
   Or double-click start-windows.bat (Windows) / run ./start-mac-linux.sh
4. Your browser opens http://127.0.0.1:8765
   Paste a website URL and click "Crawl site".
5. Press Ctrl+C in the terminal to stop the server.

Do not open index.html directly - it must be served by sitecrawler.py.

COMMAND LINE (no browser)
  python sitecrawler.py https://example.com
  python sitecrawler.py https://example.com --max-pages 20000 --workers 16 -o results
  python sitecrawler.py --help        (all options)

TROUBLESHOOTING
  Port busy:          python sitecrawler.py --port 9000
  SSL errors:         python sitecrawler.py --insecure
  "python not found": install Python from python.org and tick "Add to PATH"
