"""Copy a MOM6 restart directory and add a tiny, reproducible perturbation to potential temperature.

Usage: python perturb_restart.py <restart dir in> <restart dir out> [seed] [--ocean-only]
Adds N(0, 1e-6 degC) noise (default seed 17112026, as on the page's ANU-TUB run) to every 'Temp' value where
|Temp| < 1e20 (skips fill), in MOM6-solo restarts (MOM.res*.nc) or ACCESS-OM3 restarts (*.mom6.r.*.nc);
the 'noise floor' member: same model, same scheme, initial state different by far less than anything measurable.

--ocean-only: perturb only where Temp != 0 (land is stored as 0). Needed for ACCESS-OM3 runs with a mask table:
  MOM6 checks each restart field against its 'checksum' attribute, summing only over the processor tiles it keeps,
  so land points in dropped all-land tiles must stay 0 for the rewritten checksum to match. (Tasman RYF runs.)
If Temp has a 'checksum' attribute it is rewritten to match the new data (MOM6/FMS convention: the 64-bit integer
sum of the float64 bit patterns, wrapping, as 16 hex digits); otherwise MOM6 stops with
"MOM_restart(restore_state): Checksum of input field Temp ... does not match".
"""
import shutil, sys
from pathlib import Path
import numpy as np
import netCDF4

args = [a for a in sys.argv[1:] if not a.startswith("--")]
ocean_only = "--ocean-only" in sys.argv[1:]
src, dst = Path(args[0]), Path(args[1])
if dst.exists():
    sys.exit(f"{dst} exists; not overwriting")
shutil.copytree(src, dst)
seed = int(args[2]) if len(args) > 2 else 17112026
rng = np.random.default_rng(seed)
print(f"seed {seed}, ocean only: {ocean_only}")


def mom_checksum(x):
    s = np.asarray(x, dtype="<f8").view(np.uint64).sum(dtype=np.uint64)
    return "%16X" % int(s)


n = 0
for f in sorted(list(dst.glob("MOM.res*.nc")) + list(dst.glob("*.mom6.r.*.nc"))):
    with netCDF4.Dataset(f, "r+") as ds:
        if "Temp" in ds.variables:
            v = ds["Temp"]; a = v[:]
            mask = np.ma.getmaskarray(a) | (np.abs(np.ma.filled(a, 0)) >= 1e20)
            if ocean_only:
                mask |= np.ma.filled(a, 0) == 0
            noise = rng.normal(0.0, 1e-6, a.shape)
            v[:] = np.where(mask, a, np.ma.filled(a, 0) + noise)
            n += 1
            print(f"perturbed Temp in {f.name}: shape {a.shape}, {(~mask).sum()} points, "
                  f"max |noise| {np.abs(noise[~mask]).max():.2e}")
            if "checksum" in v.ncattrs():
                v.set_auto_maskandscale(False)
                old, new = v.getncattr("checksum"), mom_checksum(v[:])
                v.setncattr("checksum", new)
                print(f"  checksum attribute {old.strip()} -> {new.strip()}")
if n == 0:
    sys.exit("no Temp variable found in the MOM6 restart files")
