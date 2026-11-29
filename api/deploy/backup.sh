#!/bin/sh
# Writes one compressed dump of the studentsuni database and keeps the newest 14.
set -eu
umask 077
dir="$HOME/projects/studentsuni-api/backups"
tool="$HOME/projects/db/opt/mongodb-tools/bin/mongodump"
mkdir -p "$dir"
out="$dir/studentsuni-$(date +%Y%m%d-%H%M%S).archive.gz"
"$tool" --uri=mongodb://127.0.0.1:27017 --db=studentsuni --gzip --archive="$out.partial" --quiet
mv "$out.partial" "$out"
ls -1t "$dir"/studentsuni-*.archive.gz | tail -n +15 | xargs -r rm --
echo "$out"
