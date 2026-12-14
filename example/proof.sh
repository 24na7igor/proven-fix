#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -I scripts/proof.py "$@"
