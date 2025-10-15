#!/usr/bin/env bash
set -euo pipefail

CONFIG_PATH="${NEXUS_CONFIG:-/etc/nexus/config.json}"
REGIONS_PATH="${NEXUS_REGIONS_DIR:-}"
LOG_DIR="${NEXUS_LOG_DIR:-/var/log/nexus}"

if [[ ! -f "$CONFIG_PATH" ]]; then
  printf '[nexus-run-runtime] Configuration file not found: %s\n' "$CONFIG_PATH" >&2
  exit 1
fi

mkdir -p "$LOG_DIR"

if [[ -n "$REGIONS_PATH" ]]; then
  if [[ ! -d "$REGIONS_PATH" ]]; then
    printf '[nexus-run-runtime] Regions directory not found: %s\n' "$REGIONS_PATH" >&2
    exit 1
  fi
  export NEXUS_REGIONS_DIR="$REGIONS_PATH"
fi

export NEXUS_CONFIG_PATH="$CONFIG_PATH"
export NEXUS_LOG_DIR="$LOG_DIR"

exec python -m nexus.runtime_service "$CONFIG_PATH"
