#!/usr/bin/env bash
# Inicia o MCP local em stdio. O processo Python gerencia a cópia temporária do ADC.
set -euo pipefail
umask 077
PASTA="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 -I "$PASTA/criar-adc.py" --servidor "$@"
