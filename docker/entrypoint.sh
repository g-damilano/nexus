#!/usr/bin/env bash
set -euo pipefail

if [[ -n "${VIRTUAL_ENV:-}" ]];
then
  exec "$@"
fi

if [[ -d "/opt/nexus-venv" ]]; then
  source /opt/nexus-venv/bin/activate
fi

exec "$@"
