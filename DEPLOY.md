# Deploying SiteCrawler on a server

SiteCrawler normally runs on your own computer with no login. On a server it runs in **server mode**:
password login, HTTPS, only your domain accepted, crawling of private/internal addresses blocked,
and Google sign-in through your domain. Server mode turns on when `SITECRAWLER_PUBLIC_URL` is set,
and SiteCrawler refuses to start in server mode without a password (12+ characters).

## What you need

* **A VPS (virtual private server)**, not shared hosting. Shared hosting can't run a long-running
  Python program or a browser. Any provider works (for example Hostinger VPS, DigitalOcean, AWS Lightsail, Hetzner).
  * Ubuntu 22.04 or 24.04
  * **2 GB RAM minimum, 4 GB recommended** (Chromium is used for rendering, screenshots and speed tests)
  * 20 GB disk
* **A domain or subdomain** you control, for example `seo.yourdomain.com`.

## 1. Point the subdomain at the server

At your domain's DNS provider, add an **A record**: name `seo`, value = the server's IP address.
Wait until `ping seo.yourdomain.com` shows that IP (usually minutes, sometimes a few hours).

## 2. Prepare the server (once)

Log in with SSH, then:

```bash
sudo apt update && sudo apt -y upgrade
curl -fsSL https://get.docker.com | sudo sh        # installs Docker and Docker Compose
sudo ufw allow OpenSSH && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw --force enable
```

## 3. Upload SiteCrawler

From your computer (PowerShell works too):

```bash
scp site-crawler.zip root@YOUR_SERVER_IP:/opt/
```

On the server:

```bash
sudo apt -y install unzip
cd /opt && unzip site-crawler.zip && cd site-crawler
cp .env.example .env
nano .env        # set DOMAIN and SITECRAWLER_PASSWORD, then Ctrl+O, Enter, Ctrl+X
chmod 600 .env
```

Avoid the `$` character in the password (Docker Compose reads it as a variable). To keep the password out of the
file entirely, leave `SITECRAWLER_PASSWORD` empty and put a hash in `SITECRAWLER_PASSWORD_HASH`:
`docker compose run --rm sitecrawler python sitecrawler.py --hash-password`

## 4. Start it

```bash
docker compose up -d --build          # first build takes several minutes (downloads Chromium)
docker compose logs -f sitecrawler    # should say "server mode ... login required"; Ctrl+C to leave
```

Open `https://seo.yourdomain.com`. Caddy fetches a free HTTPS certificate automatically on the first visit
(this needs the DNS record from step 1 and ports 80/443 open). Log in with your password.

## 5. Google (Search Console, Analytics, Sheets) on the server

On a server, Google needs a **Web application** client (the Desktop app client only works on your own computer):

1. Google Cloud → your project → **Google Auth Platform → Clients → Create client**.
2. Application type **Web application**, name `SiteCrawler server`.
3. Under **Authorised redirect URIs** add exactly: `https://seo.yourdomain.com/api/gsc/callback`
4. Create → **Download JSON**.
5. In SiteCrawler: **Settings → Google**, paste the JSON, Save client, tick the permissions, Connect.

Your test user and enabled APIs stay the same. Keep the Desktop client for SiteCrawler on your computer.

## Railway (instead of a VPS)

Railway builds the `Dockerfile` straight from your GitHub repository. Caddy and `docker-compose.yml` aren't used:
Railway gives HTTPS itself.

1. **New Project → Deploy from GitHub repo →** your repository.
2. Service **Settings → Networking → Generate Domain** (you get something like `sitecrawler-production.up.railway.app`).
3. Service **Variables**, add:
   * `SITECRAWLER_PUBLIC_URL` = `https://` + that domain (no slash at the end)
   * `SITECRAWLER_PASSWORD` = 12+ characters
   * `RAILWAY_RUN_UID` = `0` (Railway volumes belong to root; without this the app can't write its database)
   * `TZ` = `Asia/Kolkata`
4. Right-click the service → **Attach volume**, mount path `/data` (projects, crawls and settings live there).
5. Redeploy. Railway sets `PORT`, and SiteCrawler listens on it automatically.
6. Don't set a healthcheck path: SiteCrawler only answers requests addressed to your domain.

Use at least 2 GB of memory (rendering and speed tests use Chromium). For Google, create a Web application client
with redirect `https://YOUR-RAILWAY-DOMAIN/api/gsc/callback`.

## Updating

Replace the files with the new zip (keep your `.env`), then:

```bash
cd /opt/site-crawler && docker compose up -d --build
```

Your projects, crawls and settings are kept in the `sitecrawler-data` volume.

## Backups

```bash
docker run --rm -v site-crawler_sitecrawler-data:/data -v "$PWD":/backup alpine tar czf /backup/sitecrawler-backup.tgz -C /data .
```

## Good to know

* Crawls now come from the **server's IP address**. Some sites (or firewalls such as Cloudflare) block data-centre IPs;
  if a crawl only shows "Bot check / CAPTCHA" pages, that's why.
* Logins last 7 days. **Restarting the server logs everyone out** (sessions are kept in memory).
* 5 wrong passwords from one address lock that address out for 15 minutes.
* Crawling private/internal addresses (localhost, 10.x, 192.168.x, cloud metadata) is blocked on a server.
  Set `SITECRAWLER_ALLOW_PRIVATE=1` only if you need to crawl a site on the server's own network.
* Only ports 80 and 443 (Caddy) are open; SiteCrawler itself is never exposed directly.
* It's built for **one user** (one shared password), not a multi-user team product.

## Without Docker (optional)

Install Python 3.10+, Node.js 18+, `pip install playwright pypdf`, `python -m playwright install --with-deps chromium`,
then use `deploy/sitecrawler.service` (systemd) with Caddy or Nginx in front as the HTTPS reverse proxy.
SiteCrawler must listen on 127.0.0.1 behind the proxy; never expose port 8765 directly.
