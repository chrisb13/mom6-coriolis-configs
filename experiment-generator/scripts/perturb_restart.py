"""Copy a MOM6 restart directory and add a tiny, reproducible perturbation to potential temperature.

Usage: python perturb_restart.py <restart dir in> <restart dir out> [seed]
Adds N(0, 1e-6 degC) noise (default seed 17112026, as on the page's ANU-TUB run) to every 'Temp' value where
|Temp| < 1e20 (skips fill), in MOM6-solo restarts (MOM.res*.nc) or ACCESS-OM3 restarts (*.mom6.r.*.nc);
the 'noise floor' member: same model, same scheme, initial state different by far less than anything measurable.
"""
import shutil, sys
from pathlib import Path
import numpy as np
import netCDF4

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
if dst.exists():
    sys.exit(f"{dst} exists; not overwriting")
shutil.copytree(src, dst)
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 17112026
rng = np.random.default_rng(seed)
print(f"seed {seed}")
n = 0
for f in sorted(list(dst.glob("MOM.res*.nc")) + list(dst.glob("*.mom6.r.*.nc"))):
    with netCDF4.Dataset(f, "r+") as ds:
        if "Temp" in ds.variables:
            v = ds["Temp"]; a = v[:]
            mask = np.ma.getmaskarray(a) | (np.abs(np.ma.filled(a, 0)) >= 1e20)
            noise = rng.normal(0.0, 1e-6, a.shape)
            v[:] = np.where(mask, a, np.ma.filled(a, 0) + noise)
            n += 1
            print(f"perturbed Temp in {f.name}: shape {a.shape}, max |noise| {np.abs(noise[~mask]).max():.2e}")
if n == 0:
    sys.exit("no Temp variable found in the MOM6 restart files")
