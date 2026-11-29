#!/bin/sh
# Run on the server: restores the newest backup into a scratch database, compares
# document counts with the live one, then drops the scratch database.
set -eu
db="$HOME/projects/db/opt"
latest=$(ls -1t "$HOME"/projects/studentsuni-api/backups/studentsuni-*.archive.gz | head -n 1)
"$db/mongodb-tools/bin/mongorestore" --uri=mongodb://127.0.0.1:27017 --gzip --archive="$latest" \
  --nsFrom='studentsuni.*' --nsTo='studentsuni_restore_check.*' --drop --quiet
"$db/mongosh/bin/mongosh" --quiet mongodb://127.0.0.1:27017 --eval '
  const live = db.getSiblingDB("studentsuni"), copy = db.getSiblingDB("studentsuni_restore_check");
  const bad = live.getCollectionNames().filter(n => live[n].countDocuments() !== copy[n].countDocuments());
  copy.dropDatabase();
  if (bad.length) { print("restore mismatch: " + bad); quit(1) }
  print("restore check passed")'
