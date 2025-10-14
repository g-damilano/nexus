#!/usr/bin/env bash
set -euo pipefail

if [[ -n "${VIRTUAL_ENV:-}" ]];
then
  exec "$@"
fi

if [[ -d "/opt/nexus-venv" ]]; then
  # shellcheck disable=SC1091 -- the virtualenv activation script is generated
  # during the image build.
  source /opt/nexus-venv/bin/activate
fi

# Ensure the in-tree sources are importable even if the editable installation
# metadata becomes unavailable (for example due to pip installation quirks on
# Windows hosts building the image).  This mirrors the behaviour developers get
# locally when running `pytest` without an install step.
if [[ -d "/workspace" ]]; then
  case ":${PYTHONPATH:-}:" in
    *":/workspace:"*) ;;
    *) export PYTHONPATH="/workspace${PYTHONPATH:+:${PYTHONPATH}}" ;;
  esac
fi

exec "$@"
