# Container for GitHub Codespaces (and VS Code dev containers): MOM6 solo built with gfortran, plus Python to make
# inputs and look at output. See codespaces/README.md.
FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

# The same Ubuntu packages MOM6's own GitHub CI installs (.github/actions/ubuntu-setup), plus the build tools and Python
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      gfortran gcc make autoconf automake git ca-certificates \
      openmpi-bin libopenmpi-dev libnetcdf-dev libnetcdff-dev netcdf-bin \
      python3 python3-numpy python3-netcdf4 python3-matplotlib \
    && rm -rf /var/lib/apt/lists/*

COPY build_mom6.sh /usr/local/bin/build_mom6.sh
# Keep the MOM6 source (to read, e.g. src/core/MOM_CoriolisAdv.F90); drop the build objects
RUN PREFIX=/opt/mom6 build_mom6.sh \
    && rm -rf /opt/mom6/src/MOM6/build /opt/mom6/src/MOM6/ac/deps/fms/build

ENV PATH=/opt/mom6/bin:$PATH \
    OMPI_MCA_rmaps_base_oversubscribe=1 \
    MOM6_SRC=/opt/mom6/src/MOM6
