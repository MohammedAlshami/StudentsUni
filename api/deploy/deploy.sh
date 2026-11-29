#!/bin/sh
# Run from your own machine: copies the API and content to the server over SSH,
# installs, runs the tests, imports and restarts. Safe to run again.
#   sh api/deploy/deploy.sh            code and content
#   SKIP_IMPORT=1 sh api/deploy/deploy.sh   code only
set -eu
host="${DEPLOY_HOST:-this-desktop}"
repo=$(cd "$(dirname "$0")/../.." && pwd)
remote=projects/studentsuni-api
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

(cd "$repo" && npm run --silent catalog >/dev/null && npm run --silent derived >"$work/derived.json")

ssh "$host" "mkdir -p $remote/api $remote/content/data"
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache --exclude '.env' --exclude '.venv' \
  "$repo/api/" "$host:$remote/api/"
rsync -a --delete --include='*/' --include='*.json' --exclude='*' "$repo/public/data/" "$host:$remote/content/data/"
rsync -a "$repo/src/lib/program-catalog.data.json" "$work/derived.json" "$host:$remote/content/"

ssh "$host" "SKIP_IMPORT='${SKIP_IMPORT:-}' sh -s" <<'REMOTE'
set -eu
cd "$HOME/projects/studentsuni-api"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r api/requirements-dev.txt
if [ ! -f api.env ]; then
  (umask 077; sed "s|^API_KEY=.*|API_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')|" api/.env.example > api.env)
  echo "created api.env with a new key"
fi
py="$PWD/.venv/bin/python"
(cd api && "$py" -m pytest -q -p no:cacheprovider tests)
if [ -z "$SKIP_IMPORT" ]; then
  (cd api && "$py" -m app.import_content --data ../content/data \
    --catalog ../content/program-catalog.data.json --derived ../content/derived.json | grep -v '^warning:')
fi
mkdir -p "$HOME/.config/systemd/user"
cp api/deploy/studentsuni-api.service api/deploy/studentsuni-backup.service api/deploy/studentsuni-backup.timer "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable -q studentsuni-api.service studentsuni-backup.timer
systemctl --user restart studentsuni-api.service
systemctl --user start studentsuni-backup.timer
for attempt in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS http://127.0.0.1:5020/healthz; then echo; exit 0; fi
  sleep 1
done
systemctl --user status studentsuni-api --no-pager; journalctl --user -u studentsuni-api -n 30 --no-pager; exit 1
REMOTE
