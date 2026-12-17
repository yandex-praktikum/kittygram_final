#!/usr/bin/env bash
set -euo pipefail

tag=${1:?Pass the full release SHA}
namespace=${2:?Pass the Docker Hub username}
[[ "$tag" =~ ^[a-f0-9]{40}$ && "$namespace" =~ ^[a-z0-9][a-z0-9_-]*$ ]]

cd "$HOME/kittygram"
umask 077
compose_file="compose-$tag.yml"
release_env="release-$tag.env"
printf 'DOCKERHUB_USERNAME=%s\nIMAGE_TAG=%s\n' "$namespace" "$tag" > "$release_env"
unset DOCKERHUB_USERNAME IMAGE_TAG
compose=(docker compose --project-name kittygram --env-file .env --env-file "$release_env" -f "$compose_file")

check_gateway() {
  local address
  address=$("${compose[@]}" port gateway 80) || return 1
  curl --fail --silent --show-error --retry 8 --retry-connrefused \
    --retry-delay 2 --max-time 10 "http://$address/admin/login/" -o /dev/null
}

"${compose[@]}" config --quiet
"${compose[@]}" pull

if ! {
  "${compose[@]}" up -d &&
  "${compose[@]}" exec -T backend python manage.py migrate --check &&
  "${compose[@]}" exec -T gateway nginx -t &&
  "${compose[@]}" exec -T gateway test -s /srv/static/frontend/index.html &&
  check_gateway
}; then
  "${compose[@]}" ps -a
  "${compose[@]}" logs --tail 60
  printf 'Release %s failed. See README for recovery.\n' "$tag" >&2
  exit 1
fi

if [[ -f current-release ]] && [[ "$(< current-release)" != "$tag" ]]; then
  cp current-release previous-release
fi
printf '%s\n' "$tag" > current-release.next
mv current-release.next current-release
"${compose[@]}" ps -a
