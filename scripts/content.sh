#!/bin/sh
# Edit the site's content. MongoDB on the server is the only permanent copy.
#   npm run content pull     export the database into ./content (git-ignored)
#   npm run content push     check ./content, back up the database, import
#   npm run content backup   take a backup and copy all backups to this machine
set -eu
host="${DEPLOY_HOST:-this-desktop}"
remote=projects/studentsuni-api
repo=$(cd "$(dirname "$0")/.." && pwd)
dir="$repo/content"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python="\$HOME/$remote/.venv/bin/python"

backup() {
  ssh "$host" "sh $remote/api/deploy/backup.sh >/dev/null"
  mkdir -p "$HOME/backups/studentsuni/database"
  rsync -a "$host:$remote/backups/" "$HOME/backups/studentsuni/database/"
  echo "backups copied to $HOME/backups/studentsuni/database"
}

case "${1:-}" in
  pull)
    if [ -e "$dir" ]; then echo "$dir already exists. Push it or delete it first." >&2; exit 1; fi
    ssh "$host" "rm -rf $remote/transfer && cd $remote/api && $python -m app.export_content --out ../transfer"
    rsync -a "$host:$remote/transfer/" "$dir/"
    ssh "$host" "rm -rf $remote/transfer"
    echo "exported to $dir"
    ;;
  push)
    if [ ! -d "$dir" ]; then echo "Nothing to push. Run: npm run content pull" >&2; exit 1; fi
    node "$repo/scripts/build-program-catalog.mjs" "$dir" "$work/catalog.json" >/dev/null
    (cd "$repo" && npm run --silent derived -- "$dir" >"$work/derived.json")
    backup
    ssh "$host" "rm -rf $remote/transfer && mkdir -p $remote/transfer/data"
    rsync -a --include='*/' --include='*.json' --exclude='*' "$dir/" "$host:$remote/transfer/data/"
    rsync -a "$work/catalog.json" "$work/derived.json" "$host:$remote/transfer/"
    ssh "$host" "cd $remote/api && $python -m app.import_content --data ../transfer/data \
      --catalog ../transfer/catalog.json --derived ../transfer/derived.json && rm -rf ../transfer"
    echo "Delete $dir now, so a later push cannot overwrite newer data."
    ;;
  backup) backup ;;
  *) echo "usage: npm run content pull|push|backup" >&2; exit 2 ;;
esac
