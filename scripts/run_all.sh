#!/usr/bin/env bash
# End-to-end pipeline (T-C10): data → features → models → recommendations → evaluation.
set -euo pipefail
cd "$(dirname "$0")/.."
make esci simulate features train relevance recommend evaluate
