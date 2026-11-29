#!/bin/sh
# `next dev` against the content API on the server, through an SSH tunnel.
set -eu
host="${DEPLOY_HOST:-this-desktop}"
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5020:127.0.0.1:5020 "$host" &
tunnel=$!
trap 'kill $tunnel 2>/dev/null' EXIT INT TERM
curl -fsS -o /dev/null --retry 10 --retry-delay 1 --retry-connrefused http://127.0.0.1:5020/healthz
CONTENT_API_URL=http://127.0.0.1:5020
CONTENT_API_KEY=$(ssh "$host" "sed -n 's/^API_KEY=//p' projects/studentsuni-api/api.env")
export CONTENT_API_URL CONTENT_API_KEY
npx next dev "$@"
