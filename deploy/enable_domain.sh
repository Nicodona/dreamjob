#!/bin/bash
# On the server, once. Puts DreamJob on apply.martac.org:
#  1. backs up the shared Caddy and platform settings,
#  2. lets the platform's certificate check approve "apply" (PLATFORM_TLS_HOSTS),
#     then replaces the two platform web replicas while a stand-in answers,
#     so schools never see a gap,
#  3. adds the DreamJob block to the Caddyfile, checks it, reloads Caddy,
#  4. checks the school sites and DreamJob answer.
# Stops at the first problem.
set -uo pipefail
NAME=apply
HOST=apply.martac.org
LEWA=/opt/lewa/deploy
B=/opt/lewa/backups/$(date +%Y%m%d_%H%M%S)_dreamjob_domain
mkdir -p "$B" && cp -p "$LEWA/.env" "$B/lewa.env" && cp -p "$LEWA/Caddyfile" "$B/Caddyfile"
echo "cameroon $(TZ=Africa/Douala date +%H:%M), backup $B"

code() { curl -s -o /dev/null -m 20 -w '%{http_code}' "$1"; }
echo "before: martac.org $(code https://martac.org/) demo $(code https://demo.martac.org/api/health/) ccec $(code https://caromabamenda.org/)"

if grep -qE "^PLATFORM_TLS_HOSTS=(.*,)?$NAME(,|$)" "$LEWA/.env"; then
  echo "$NAME already approved in PLATFORM_TLS_HOSTS"
else
  sed -i "s/^PLATFORM_TLS_HOSTS=\(.*\)$/PLATFORM_TLS_HOSTS=\1,$NAME/" "$LEWA/.env"
  grep '^PLATFORM_TLS_HOSTS=' "$LEWA/.env"
  touch /etc/lewa/watchdog.pause 2>/dev/null || true
  python3 /opt/investam/deploy/roll_platform_web.py
  rc=$?
  rm -f /etc/lewa/watchdog.pause
  if [ $rc -ne 0 ]; then echo "STOP: platform roll failed (rc $rc). Backup in $B"; exit 1; fi
fi
for c in lewa-web-1 lewa-web-2; do echo "$c PLATFORM_TLS_HOSTS=$(docker exec $c printenv PLATFORM_TLS_HOSTS)"; done
ask=$(docker exec lewa-web-1 python -c "import urllib.request as u
try: print(u.urlopen(u.Request('http://localhost:8000/api/platform/tls-check/?domain=$HOST', headers={'Host': 'localhost'}), timeout=10).status)
except Exception as e: print(getattr(e, 'code', e))")
echo "certificate check for $HOST: $ask"
[ "$ask" = "200" ] || { echo "STOP: the platform does not approve $HOST yet"; exit 1; }

if grep -qxF "$NAME"'.{$DOMAIN} {' "$LEWA/Caddyfile"; then
  echo "Caddy block already there"
else
  cat /opt/dreamjob/deploy/caddy-dream.snippet >> "$LEWA/Caddyfile"
  if ! docker exec lewa-caddy-1 caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile > /tmp/dreamjob_caddy_validate.log 2>&1; then
    tail -5 /tmp/dreamjob_caddy_validate.log
    cat "$B/Caddyfile" > "$LEWA/Caddyfile"
    echo "STOP: Caddyfile did not validate, restored the old one"; exit 1
  fi
  echo "Caddyfile valid"
  timeout 25 docker exec lewa-caddy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile > /tmp/dreamjob_caddy_reload.log 2>&1
  echo "reload sent (rc $?)"
fi

sleep 3
for i in 1 2 3 4 5 6 7 8; do
  r=$(code "https://$HOST/api/health/")
  [ "$r" = "200" ] && break
  sleep 5
done
echo "after: apply $(code https://$HOST/api/health/) martac.org $(code https://martac.org/) demo $(code https://demo.martac.org/api/health/) ccec $(code https://caromabamenda.org/) mentor $(code https://mentor.martac.org/) post $(code https://post.martac.org/api/health/)"
echo DONE
