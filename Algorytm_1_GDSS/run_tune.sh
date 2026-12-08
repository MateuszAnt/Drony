#!/usr/bin/env bash
# run_tune.sh - uruchamia strojenie GDSS w WSL Ubuntu.
#
# Uzycie:
#   bash run_tune.sh                 # pelny przebieg
#   bash run_tune.sh --quick         # szybki podglad
#   bash run_tune.sh --sigma 3 4 5 6 # wlasna lista sigma
# Wszystkie argumenty sa przekazywane dalej do tune_gdss.py.

set -euo pipefail
cd "$(dirname "$0")"

VENV_DIR=".venv"

# 1) srodowisko wirtualne (tworzone raz)
if [ ! -d "$VENV_DIR" ]; then
    echo ">> Tworze srodowisko wirtualne ($VENV_DIR)..."
    if ! python3 -m venv "$VENV_DIR" 2>/dev/null; then
        echo "!! Brak python3-venv. Zainstaluj:"
        echo "     sudo apt update && sudo apt install -y python3-venv python3-pip"
        exit 1
    fi
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

# 2) zaleznosci
echo ">> Sprawdzam zaleznosci (numpy, scipy, matplotlib)..."
python -m pip install --quiet --upgrade pip
python -m pip install --quiet numpy scipy matplotlib

# 3) strojenie
echo ">> Start strojenia GDSS..."
python tune_gdss.py "$@"

echo ">> Gotowe. Wyniki: tune_results.csv oraz tune_gdss.png"
