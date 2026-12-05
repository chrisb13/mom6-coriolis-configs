#!/bin/bash
# Build the MOM6 ocean-only (solo) executable with gfortran, from the same MOM6 commit as the Gadi release
# (access-om3/2026.05.004 -> access-mom6 2026.05.003 = ACCESS-NRI/MOM6 d11a149) and the same FMS version (2025.03).
# Uses MOM6's own autoconf build (ac/), as MOM6's GitHub CI does; symmetric memory (the default), like the release.
#   PREFIX=/opt/mom6 JOBS=4 .devcontainer/build_mom6.sh
# Installs $PREFIX/bin/mom6-solo. Needs: gfortran, MPI (mpifort), netCDF-Fortran, autoconf, automake, make, git.
set -euo pipefail
MOM6_URL=${MOM6_URL:-https://github.com/ACCESS-NRI/MOM6.git}
MOM6_COMMIT=${MOM6_COMMIT:-d11a149ccba676d524312328f7eb62560a156dc3}
FMS_COMMIT=${FMS_COMMIT:-2025.03}
PREFIX=${PREFIX:-/opt/mom6}
SRC=${SRC:-$PREFIX/src}
JOBS=${JOBS:-$(nproc)}

mkdir -p "$SRC" "$PREFIX/bin"
if [ ! -d "$SRC/MOM6/.git" ]; then
  git clone --quiet "$MOM6_URL" "$SRC/MOM6"
fi
cd "$SRC/MOM6"
git checkout --quiet "$MOM6_COMMIT"
git submodule update --init --recursive --quiet

# FMS (and mkmf) into ac/deps
FC=mpifort CC=mpicc make -C ac/deps -j "$JOBS" FMS_COMMIT="$FMS_COMMIT"

# MOM6
(cd ac && autoreconf -i)
mkdir -p build && cd build
FC=mpifort CC=mpicc ../ac/configure --quiet
make -j "$JOBS"
install -m 755 MOM6 "$PREFIX/bin/mom6-solo"
echo "built $PREFIX/bin/mom6-solo from MOM6 $MOM6_COMMIT, FMS $FMS_COMMIT"
