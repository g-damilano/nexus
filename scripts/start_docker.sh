#!/usr/bin/env bash
set -euo pipefail

# Determine the repository root (parent directory of this script).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

IMAGE_NAME="nexus-tests-bullseye"
DOCKERFILE="$REPO_ROOT/docker/Dockerfile.debian-bullseye"

# Resolve the credential encryption key at runtime; never hardcode it here.
# Priority: NEXUS_CREDENTIAL_KEY env var, then NEXUS_CREDENTIAL_FILE secret file.
if [[ -z "${NEXUS_CREDENTIAL_KEY:-}" ]]; then
  if [[ -n "${NEXUS_CREDENTIAL_FILE:-}" ]]; then
    if [[ ! -f "$NEXUS_CREDENTIAL_FILE" ]]; then
      echo "Error: NEXUS_CREDENTIAL_FILE points to a missing file: $NEXUS_CREDENTIAL_FILE" >&2
      exit 1
    fi
    NEXUS_CREDENTIAL_KEY="$(cat "$NEXUS_CREDENTIAL_FILE")"
  fi
fi
if [[ -z "${NEXUS_CREDENTIAL_KEY:-}" ]]; then
  echo "Error: no credential key resolved. Supply it before starting:" >&2
  echo "  - set the NEXUS_CREDENTIAL_KEY environment variable to the key, or" >&2
  echo "  - point NEXUS_CREDENTIAL_FILE at a file containing the key." >&2
  exit 1
fi

# Build the docker image.
echo "Building Docker image \"$IMAGE_NAME\" using $DOCKERFILE"
docker build -f "$DOCKERFILE" -t "$IMAGE_NAME" "$REPO_ROOT"

# Ensure required files/directories exist before mounting.
CONFIG_FILE="$REPO_ROOT/nexus_config.json"
REGIONS_DIR="$REPO_ROOT/regions"

if [[ ! -f "$CONFIG_FILE" ]]; then
  echo "Error: Expected config file not found at $CONFIG_FILE" >&2
  exit 1
fi

if [[ ! -d "$REGIONS_DIR" ]]; then
  echo "Error: Expected regions directory not found at $REGIONS_DIR" >&2
  exit 1
fi

# Run the container with the desired configuration.
docker run --rm -it \
  --cap-add=NET_ADMIN \
  --device /dev/net/tun \
  -v "$REPO_ROOT":/workspace \
  -v "$CONFIG_FILE":/etc/nexus/config.json:ro \
  -v "$REGIONS_DIR":/data/regions:ro \
  -e NEXUS_CONFIG=/etc/nexus/config.json \
  -e NEXUS_REGIONS_DIR=/data/regions \
  -e NEXUS_LOG_DIR=/var/log/nexus \
  -e NEXUS_CREDENTIAL_KEY="$NEXUS_CREDENTIAL_KEY" \
  -p 8080:8080 \
  -p 8081:8081 \
  -p 8082:8082 \
  -p 8083:8083 \
  -p 8084:8084 \
  -p 8085:8085 \
  -p 9102:9102 \
  "$IMAGE_NAME" \
  bash
