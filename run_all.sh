#!/usr/bin/env bash
# Rebuilds every deliverable from the raw CSVs in data/. Needs Python 3.12+ and (for the PNG snapshots of the maps)
# the system libraries Chrome needs: on Ubuntu `sudo apt-get install -y libnss3 libgbm1 libasound2t64 libatk1.0-0t64 libatk-bridge2.0-0t64 libcups2t64 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2`
# and once `plotly_get_chrome -y`.
set -euo pipefail
cd "$(dirname "$0")"
pip install -q -r requirements.txt
(cd data && sha256sum -c SHA256SUMS)          # raw files unchanged
python3 -m pytest -q tests                    # guide check values vs live results
python3 verify_independent.py                 # stdlib-only recomputation
python3 build_notebook.py                     # executes notebook_src.py -> covid_analysis.ipynb, writes outputs/
mkdir -p images && cp outputs/*.png images/   # README gallery
python3 build_readme.py                       # README.md, every number read from the pipeline
echo "run_all finished"
