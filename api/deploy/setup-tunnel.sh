#!/bin/sh
# Run once on the server, after deploy.sh. Creates a dedicated tunnel so other
# sites' tunnels are untouched. The first step prints a Cloudflare link: open it
# and authorise the malaysia2study.com zone.
set -eu
zone=malaysia2study.com
host=api.$zone
name=studentsuni
cloudflared="$HOME/projects/db/opt/cloudflared/cloudflared"
dir="$HOME/projects/studentsuni-api/tunnel"
cert="$dir/cert.pem"
mkdir -p "$dir" && chmod 700 "$dir"

if [ ! -f "$cert" ]; then
  if [ -e "$HOME/.cloudflared/cert.pem" ]; then
    echo "$HOME/.cloudflared/cert.pem already exists; move it aside first." >&2; exit 1
  fi
  echo "Authorise the zone $zone (not any other zone) in the browser."
  "$cloudflared" tunnel login
  mv "$HOME/.cloudflared/cert.pem" "$cert"
fi
if [ ! -f "$dir/credentials.json" ]; then
  "$cloudflared" tunnel --origincert "$cert" create --credentials-file "$dir/credentials.json" "$name"
fi
id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["TunnelID"])' "$dir/credentials.json")

# With the wrong zone, cloudflared silently creates host.otherzone instead.
out=$("$cloudflared" tunnel --origincert "$cert" route dns "$id" "$host" 2>&1) || { echo "$out" >&2; exit 1; }
echo "$out"
if echo "$out" | grep -qF "$host."; then
  echo "Wrong zone authorised. Delete the record shown above, remove $cert and run again." >&2; exit 1
fi

umask 077
cat > "$dir/config.yml" <<CONFIG
tunnel: $id
credentials-file: $dir/credentials.json
metrics: 127.0.0.1:20246
ingress:
  - hostname: $host
    service: http://127.0.0.1:5020
  - service: http_status:404
CONFIG
cp "$HOME/projects/studentsuni-api/api/deploy/cloudflared-studentsuni.service" "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable -q --now cloudflared-studentsuni.service
echo "Tunnel running. Check in a minute: curl https://$host/healthz"
