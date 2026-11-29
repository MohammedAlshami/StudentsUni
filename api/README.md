# Content API

Read-only FastAPI service that serves the site's content from MongoDB. It runs on
the home server as systemd **user** services (linger on, so they start at boot).

| Unit | What it does |
|---|---|
| `studentsuni-api` | API on `127.0.0.1:5020`, restarted automatically |
| `studentsuni-backup.timer` | Daily dump of the `studentsuni` database, newest 14 kept |
| `cloudflared-studentsuni` | Publishes the API as `api.malaysia2study.com` |

Everything on the server lives in `~/projects/studentsuni-api/`.

## Deploy the API

```sh
sh api/deploy/deploy.sh   # copies the code, runs the tests, restarts
```

## Content

**MongoDB is the only permanent copy of the content**; there are no data files in
the repo. To change it, from your own machine:

```sh
npm run content pull      # export the database into ./content (git-ignored)
# edit the files, or run the scrapers in scrape/map on them
npm run content push      # check, back up, import
rm -r content
```

`push` rebuilds the programme catalog and site totals, takes a backup, checks
every file, and compares the database with the source before replacing live
collections. It **replaces** the content, so a file you delete is deleted from
the database, and pushing an old export overwrites newer changes. Always start
with a fresh `pull`. Each collection is swapped on its own, so requests during
the swap can see a mix of old and new. The site refreshes cached pages within
about a day; a site deploy starts with a new cache.

## Tunnel (once)

```sh
ssh -t this-desktop 'sh projects/studentsuni-api/api/deploy/setup-tunnel.sh'
```

Open the link it prints and authorise **malaysia2study.com**.

## Running and deploying the website

The website needs the API to run and to build.

```sh
npm run dev:db   # next dev against the server, through an SSH tunnel
```

Before the first deploy, `https://api.malaysia2study.com/healthz` must answer.
The key is in `api.env` on the server.

1. Give the Worker its runtime secrets (each command updates the live Worker):
   ```sh
   npx wrangler secret put CONTENT_API_URL   # https://api.malaysia2study.com
   npx wrangler secret put CONTENT_API_KEY
   ```
2. Export the same two variables in your shell, then `npm run deploy`. The build
   needs them too. Keep them out of `.env*` files: OpenNext copies those into the
   Worker bundle.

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

Daily backups stay on the server. `npm run content backup` takes one and copies
them all to `~/backups/studentsuni/database` on your machine; run it regularly.

Tests need a local MongoDB and use a temporary database:
`pip install -r requirements-dev.txt && python -m pytest tests`.
