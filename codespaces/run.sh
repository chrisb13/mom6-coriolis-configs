#!/bin/bash
# Run one of the simple configurations of this repository with the container's mom6-solo (no payu needed).
#   codespaces/run.sh toy-8x8 [CORIOLIS_SCHEME]          8x8 toy, one 1 s step: seconds
#   codespaces/run.sh gyre    [CORIOLIS_SCHEME] [DAYS]   wind-driven gyre, 25 km (page: 180 days)
#   codespaces/run.sh jet     [CORIOLIS_SCHEME] [DAYS]   two-layer jet, 10 km, 64x64 (page: 400 days)
#   codespaces/run.sh double-gyre [CORIOLIS_SCHEME] [DAYS]  MOM6's double gyre, 44x40, 2 layers (film: 30 years)
# OMEGA=<s-1> sets the planet's rotation rate (e.g. OMEGA=-7.2921e-5 spins it backwards); codespaces/spin.sh runs
# the film's three double-gyre experiments and compares them.
# The configuration is taken from its branch (origin/<name>) into runs/<name>-<scheme>/; CORIOLIS_SCHEME and DAYS
# go into MOM_override. NP=<n> runs on n processes (default 1).
set -euo pipefail
cfg=${1:?usage: [OMEGA=<s-1>] codespaces/run.sh toy-8x8|gyre|jet|double-gyre [CORIOLIS_SCHEME] [DAYS]}
scheme=${2:-SADOURNY75_ENSTRO}
days=${3:-}
NP=${NP:-1}
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
ref=origin/$cfg
git -C "$repo" rev-parse --verify --quiet "$ref" >/dev/null || git -C "$repo" fetch --quiet origin "$cfg:refs/remotes/origin/$cfg"
run=$repo/runs/$cfg-$scheme${days:+-${days}d}${OMEGA:+-omega$OMEGA}
rm -rf "$run" && mkdir -p "$run/INPUT" "$run/RESTART"
git -C "$repo" archive "$ref" | tar -x -C "$run"
cd "$run"
[ -f input/make_inputs.py ] && python3 input/make_inputs.py INPUT >/dev/null
{ echo "#override CORIOLIS_SCHEME = \"$scheme\""; [ -n "$days" ] && echo "#override DAYMAX = $days"
  [ -n "${OMEGA:-}" ] && echo "#override OMEGA = $OMEGA"; true; } >> MOM_override
echo "running $cfg with CORIOLIS_SCHEME = $scheme${OMEGA:+, OMEGA = $OMEGA}${days:+ for $days days} on $NP process(es) in $run"
start=$(date +%s)
mpirun -np "$NP" mom6-solo > mom6.out 2>&1 || { tail -30 mom6.out; exit 1; }
echo "done in $(( $(date +%s) - start )) s; last lines of ocean.stats:"
tail -2 ocean.stats
case $cfg in
  toy-8x8) python3 "$repo/codespaces/toy_check.py" "$run" ;;
  double-gyre) [ -z "${SPIN_BATCH:-}" ] && python3 "$repo/codespaces/plot_spin.py" "$run"; true ;;
  *) python3 "$repo/codespaces/plot.py" "$run" ;;
esac
