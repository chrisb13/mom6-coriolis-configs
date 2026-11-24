# %% [markdown]
# # Tasman Sea hierarchy (RYF), step 1: cut one repeat year of IC/OBC from ACCESS-OM2-01 RYF9091
#
# Written with Claude Code for @chrisb13 (2026-11-24). Please check carefully.
#
# Source: ACCESS-OM2 0.1° run `01deg_jra55v13_ryf9091` (ik11), forced by the JRA55-do v1.3 repeat-year
# forcing (May 1990 - Apr 1991; Stewart et al. 2020). We take one model year (default 2090, ~190 years into the
# run, when daily 3D u/v/temp/salt were saved) and relabel it to 1900 (both are 365-day years; OM2 uses NOLEAP),
# the start year of the ACCESS-OM3 RYF configurations. The regional model then cycles this year
# (regional-mom6 `repeat_year_forcing=True` marks the boundary time axis as modulo).
#
# Output names follow regional-mom6: `ic_unprocessed.nc` (1 Jan) and `{north,south,east,west}_unprocessed.nc`.

# %% tags=["parameters"]
om2_dir = "/g/data/cj50/access-om2/raw-output/access-om2-01/01deg_jra55v13_ryf9091"   # (also linked from ik11/outputs)
om2_year = 2090
outputs = [756, 757, 758, 759]   # OM2 output dirs holding om2_year (3-month segments, checked below)
label_year = 1900
longitude_extent = [145, 180]
latitude_extent = [-48, -25]
buffer = 0.3
out_dir = "/g/data/tm70/cyb561/repos/claude/mom6-idealised-configs/tasman/raw/om2-01-ryf9091_y2090"
n_workers = 12

# %%
import glob, os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
import xarray as xr
import regional_mom6 as rmom6

print("regional-mom6", rmom6.__version__, "| xarray", xr.__version__)
os.makedirs(out_dir, exist_ok=True)

# %% [markdown]
# ## Files for the chosen year (3 monthly files per variable per 3-month segment)

# %%
vars3d = ["u", "v", "temp", "salt"]
files = {v: [] for v in vars3d}
eta_files = []
for o in outputs:
    od = f"{om2_dir}/output{o:03d}/ocean"
    stamp = open(f"{od}/time_stamp.out").read().split()
    print(f"output{o}: segment starts {stamp[0]}-{stamp[1]}")
    for v in vars3d:
        files[v] += sorted(glob.glob(f"{od}/ocean_daily_3d_{v}_??.nc"))
    eta_files.append(f"{od}/ocean_daily.nc")
for v in vars3d:
    assert len(files[v]) == 12, (v, files[v])
    print(v, [os.path.relpath(f, om2_dir) for f in files[v][:2]], "...")

# %%
lonc = ["xu_ocean", "xt_ocean"]
latc = ["yu_ocean", "yt_ocean"]
W, E = longitude_extent
S, N = latitude_extent
b = buffer

def lon_slice(ds, lons, coords=lonc):
    """Select a longitude range from OM2 (-280..80) and relabel to 0..360 (no seam crossing here)."""
    lo, hi = lons
    shift = 360 if lo > 80 else 0
    assert (hi - shift) <= 80 and (lo - shift) >= -280
    for c in [c for c in coords if c in ds.dims]:
        ds = ds.sel({c: slice(lo - shift, hi - shift)})
        ds = ds.assign_coords({c: ds[c] + shift})
    return ds

def lat_slice(ds, lats):
    return ds.sel({c: slice(*lats) for c in latc if c in ds.dims})

regions = {
    "east":  lambda ds: lat_slice(lon_slice(ds, [E - b, E + b]), [S - b, N + b]),
    "west":  lambda ds: lat_slice(lon_slice(ds, [W - b, W + b]), [S - b, N + b]),
    "north": lambda ds: lat_slice(lon_slice(ds, [W - b, E + b]), [N - b, N + b]),
    "south": lambda ds: lat_slice(lon_slice(ds, [W - b, E + b]), [S - b, S + b]),
}
ic_region = lambda ds: lat_slice(lon_slice(ds, [W - b, E + b]), [S - b, N + b])

def open_om2(f):
    ds = xr.open_dataset(f, decode_timedelta=False, use_cftime=True)
    yrs = {t.year for t in ds.time.values}
    assert yrs == {om2_year}, (f, yrs)
    return ds

def do_month(i):
    t0 = time.time()
    out = {k: [] for k in regions}
    ic = []
    for v in vars3d:
        with open_om2(files[v][i]) as ds:
            da = ds[[v]]
            for k, f in regions.items():
                out[k].append(f(da).load())
            if i == 0:
                ic.append(ic_region(da.isel(time=0)).load())
    res = {k: xr.merge(vs) for k, vs in out.items()}
    if i == 0:
        res["ic"] = xr.merge(ic)
    return i, res, time.time() - t0

# %%
t0 = time.time()
parts = {}
with ProcessPoolExecutor(max_workers=n_workers) as pool:
    for i, res, dt_ in pool.map(do_month, range(12)):
        parts[i] = res
        print(f"month {i+1:02d} done in {dt_:.0f} s")
print(f"all months read in {time.time()-t0:.0f} s")

# %% [markdown]
# ## Sea surface height, relabel the year, write

# %%
eta = xr.concat([open_om2(f)[["eta_t"]] for f in eta_files], dim="time")
assert eta.sizes["time"] == 365, eta.sizes

def relabel(ds):
    """Replace the OM2 NOLEAP times of om2_year by the same day-of-year times in label_year (365-day year)."""
    doy = np.array([t.dayofyr - 1 for t in ds.time.values])
    hours = np.array([t.hour for t in ds.time.values])
    new = (np.datetime64(f"{label_year}-01-01T00:00") + doy.astype("timedelta64[D]")
           + hours.astype("timedelta64[h]"))
    return ds.assign_coords(time=new)

def write(ds, name):
    ds.drop_encoding().to_netcdf(f"{out_dir}/{name}_unprocessed.nc")
    msg = f"{name}: {dict(ds.sizes)}"
    if "time" in ds.dims:
        msg += f"  time {str(ds.time.values[0])[:16]} .. {str(ds.time.values[-1])[:16]}"
    print(msg)

ic = xr.merge([parts[0]["ic"], ic_region(eta.isel(time=0)).load()])
ic = relabel(ic.expand_dims("time")).isel(time=0)
write(ic, "ic")
for k, f in regions.items():
    ds3 = xr.concat([parts[i][k] for i in range(12)], dim="time")
    assert ds3.sizes["time"] == 365, (k, ds3.sizes)
    ds = xr.merge([relabel(ds3), relabel(f(eta).load())], join="inner")
    assert ds.sizes["time"] == 365, (k, ds.sizes)
    write(ds, k)

# %%
for f in sorted(glob.glob(f"{out_dir}/*_unprocessed.nc")):
    print(os.path.basename(f), f"{os.path.getsize(f)/1e9:.2f} GB")
