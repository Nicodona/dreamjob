#!/usr/bin/env bash
# Builds the web version of the app into backend/webapp/. The API serves it at
# https://apply.martac.org/ (phones, tablets and computers). Run it after changing
# the app and before a backend deploy, then commit backend/webapp/.
set -eu
cd "$(dirname "$0")"
rm -rf dist-web
npx expo export --platform web --output-dir dist-web
rm -f dist-web/metadata.json
# A gzip copy next to each script: WhiteNoise sends it to browsers that take it
# (about a quarter of the size, which matters on mobile data).
find dist-web -name '*.js' -exec gzip -k -9 {} \;
# Emptied and filled rather than replaced: Windows refuses to remove a folder a terminal is in.
mkdir -p ../backend/webapp
find ../backend/webapp -mindepth 1 -delete
cp -r dist-web/. ../backend/webapp/
rm -rf dist-web
echo "built: $(ls ../backend/webapp/_expo/static/js/web/)"
