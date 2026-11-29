# Content API

Read-only FastAPI service that serves the site's content from MongoDB. It runs on
the home server as systemd **user** services (linger on, so they start at boot).

| Unit | What it does |
|---|---|
| `studentsuni-api` | API on `127.0.0.1:5020`, restarted automatically |
| `studentsuni-backup.timer` | Daily dump of the `studentsuni` database, newest 14 kept |
| `cloudflared-studentsuni` | Publishes the API as `api.malaysia2study.com` |

Everything on the server lives in `~/projects/studentsuni-api/`.

## Deploy and update content

From your own machine, with SSH access to the server:

```sh
sh api/deploy/deploy.sh                 # code + content from your working copy
SKIP_IMPORT=1 sh api/deploy/deploy.sh   # code only
```

The script rebuilds the programme catalog and site totals, runs the tests on the
server, imports, and restarts. The import checks every file first and compares
the database with the source before replacing live collections. Each collection
is swapped on its own, so requests during the swap can see a mix of old and new.

**After scraping new data, run this script** to get it into MongoDB. The site
refreshes cached pages within about a day; a site deploy starts with a new cache.

## Tunnel (once)

```sh
ssh -t this-desktop 'sh projects/studentsuni-api/api/deploy/setup-tunnel.sh'
```

Open the link it prints and authorise **malaysia2study.com**.

## Switching the website to the API

Without `CONTENT_API_URL`, the site reads `public/data` and prerenders every page
(the old, large build). With it, detail pages render on first visit.

Do this only once `https://api.malaysia2study.com/healthz` answers. The key is in
`api.env` on the server.

1. Give the Worker its runtime secrets (each command updates the live Worker, and
   the code already deployed ignores them):
   ```sh
   npx wrangler secret put CONTENT_API_URL   # https://api.malaysia2study.com
   npx wrangler secret put CONTENT_API_KEY
   ```
2. Export the same two variables in your shell, then `npm run deploy`. The build
   needs them too. Keep them out of `.env*` files: OpenNext copies those into the
   Worker bundle.

To go back, delete the `CONTENT_API_URL` secret and deploy without the variables.

## Security

- Only fixed `GET` routes; all except `/healthz` need the `x-api-key` header.
  API docs are disabled. Failed logins and total traffic are rate limited.
- Listens on loopback only.
- Runs inside bubblewrap: no access to the rest of the home directory, `api.env`
  or backups. (systemd's filesystem sandboxing does not take effect in user units
  on this server.)

## Operations

```sh
systemctl --user status studentsuni-api
journalctl --user -u studentsuni-api -f
sh ~/projects/studentsuni-api/api/deploy/test-restore.sh   # prove the newest backup restores
```

Backups stay on the server. Copy them elsewhere with:

```sh
rsync -a this-desktop:projects/studentsuni-api/backups/ ~/backups/studentsuni/
```

Tests need a local MongoDB and use a temporary database:
`pip install -r requirements-dev.txt && python -m pytest tests`.
