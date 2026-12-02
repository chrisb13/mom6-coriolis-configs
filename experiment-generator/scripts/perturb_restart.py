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
Restarts written with an IO_LAYOUT are split into tile files (<name>.nc.0000, .0001, ...). The checksum attribute is
then the checksum of the whole field, the same in every tile, and equals the wrapping sum over all tiles (checked on
the 25 km ACCESS-OM3 restart, 52 tiles): every tile is perturbed and gets the new whole-field checksum.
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


n = 0
files = sorted(set(dst.glob("MOM.res*.nc")) | set(dst.glob("*.mom6.r.*.nc")) | set(dst.glob("*.mom6.r.*.nc.[0-9]*")))
total, tiles = np.uint64(0), []      # whole-field checksum and the files holding Temp (one, or all tiles of one field)
for f in files:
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
                  f"max |noise| {np.abs(noise[~mask]).max() if (~mask).any() else 0:.2e}")
            if "checksum" in v.ncattrs():
                v.set_auto_maskandscale(False)
                with np.errstate(over="ignore"):
                    total = total + np.asarray(v[:], dtype="<f8").view(np.uint64).sum(dtype=np.uint64)
                tiles.append((f, v.getncattr("checksum").strip()))
if n == 0:
    sys.exit("no Temp variable found in the MOM6 restart files")
if tiles:
    new = "%16X" % int(total)
    for f, old in tiles:
        with netCDF4.Dataset(f, "r+") as ds:
            ds["Temp"].setncattr("checksum", new)
    print(f"checksum attribute {tiles[0][1]} -> {new.strip()} in {len(tiles)} file(s)")
