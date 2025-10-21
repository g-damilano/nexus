#!/usr/bin/env bash
set -euo pipefail

# Determine the repository root (parent directory of this script).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

IMAGE_NAME="nexus-tests-bullseye"
DOCKERFILE="$REPO_ROOT/docker/Dockerfile.debian-bullseye"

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
  -e NEXUS_CREDENTIAL_KEY="tOPB9040nDOaHEfCGdlwIIB51uQkJdb51sJis0d3Q9k=" \
  -p 8080:8080 \
  -p 8081:8081 \
  -p 8082:8082 \
  -p 8083:8083 \
  -p 8084:8084 \
  -p 8085:8085 \
  -p 9102:9102 \
  "$IMAGE_NAME" \
  bash
