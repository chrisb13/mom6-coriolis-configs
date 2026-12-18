#!/bin/bash
# The film's experiment in your browser: MOM6's double gyre three times, changing only the planet's spin, then a plot.
#   codespaces/spin.sh [YEARS]      default 1 model year each (a few minutes); the film ran 30
# Our spin (OMEGA = 7.2921e-5 s-1), spinning backwards (-7.2921e-5) and almost no spin (7.2921e-8, 1/1000).
# Writes runs/double-gyre-*/ and runs/spin.png. NP=<n> sets the MPI processes (default: all cores).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
years=${1:-1}
export NP=${NP:-$(nproc)}
for om in 7.2921e-5 -7.2921e-5 7.2921e-8; do
  SPIN_BATCH=1 OMEGA=$om "$here/run.sh" double-gyre SADOURNY75_ENERGY $(( years * 365 ))
done
python3 "$here/plot_spin.py"
