#!/bin/bash
# On the server. DreamJob only (dream-web, dream-db; dream-llm is left running): the schools are not touched.
# Needs /tmp/dreamjob_backend.tar (made on the laptop with
# `git -c core.autocrlf=false archive --format=tar HEAD:backend`) and, the first
# time, /opt/dreamjob/deploy/.env filled in from .env.example.
set -u
TS=$(date +%Y%m%d_%H%M%S)
B=/opt/lewa/backups/${TS}_dreamjob
mkdir -p "$B" /opt/dreamjob/deploy
echo "start $(date -u +%H:%M:%S) UTC, cameroon $(TZ=Africa/Douala date +%H:%M)"
[ -f /opt/dreamjob/deploy/.env ] || { echo "STOP: /opt/dreamjob/deploy/.env is missing"; echo DEPLOY-END; exit 1; }
[ -f /opt/dreamjob/deploy/docker-compose.yml ] || { echo "STOP: copy deploy/docker-compose.yml to /opt/dreamjob/deploy first"; echo DEPLOY-END; exit 1; }
if docker ps --format '{{.Names}}' | grep -qx dream-db; then
  cp -a /opt/dreamjob/backend "$B/backend" 2>/dev/null
  docker exec dream-db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$B/dream-db.sql" || { echo "STOP: no database copy"; echo DEPLOY-END; exit 1; }
  echo "backup: $B ($(du -sh "$B" | cut -f1))"
else
  echo "first install: nothing to back up"
fi
rm -rf /opt/dreamjob/backend.new && mkdir /opt/dreamjob/backend.new
tar xf /tmp/dreamjob_backend.tar -C /opt/dreamjob/backend.new || { echo "STOP: archive"; echo DEPLOY-END; exit 1; }
rm -rf /opt/dreamjob/backend.old
[ -d /opt/dreamjob/backend ] && mv /opt/dreamjob/backend /opt/dreamjob/backend.old
mv /opt/dreamjob/backend.new /opt/dreamjob/backend
cd /opt/dreamjob/deploy || exit 1
docker compose up -d --build dream-web 2>&1 | tail -2 | cut -c1-100
for i in $(seq 1 40); do s=$(docker inspect -f '{{.State.Health.Status}}' dream-web 2>/dev/null); [ "$s" = healthy ] && break; sleep 4; done
echo "dream-web: $s"
echo "migrations: $(docker exec dream-web python manage.py showmigrations core 2>/dev/null | tail -1 | tr -s ' ')"
echo "owner account: $(docker exec dream-web python manage.py shell -c 'from core.models import Profile; print(Profile.objects.count())' 2>/dev/null | tail -1) (0 means: run setup_owner once, see CLAUDE.md)"
echo "health inside: $(docker exec dream-web python -c "import urllib.request as u; print(u.urlopen(u.Request('http://localhost:8000/api/health/', headers={'Host': 'dream-web'}), timeout=5).status)")"
echo "ai model: $(docker inspect -f '{{.State.Health.Status}}' dream-llm 2>/dev/null || echo missing), models: $(docker exec dream-llm ollama list 2>/dev/null | awk 'NR>1{print $1}' | tr '\n' ' ')"
echo "errors in 2 min: $(docker logs --since 2m dream-web 2>&1 | grep -c -E 'Traceback|Internal Server Error')"
echo "rollback: copy $B/backend back to /opt/dreamjob/backend and run docker compose up -d --build dream-web"
echo DEPLOY-END
