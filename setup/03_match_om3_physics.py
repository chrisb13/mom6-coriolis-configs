# %% [markdown]
# # Tasman Sea hierarchy (RYF), step 3: match the ocean physics to the ACCESS-OM3 global configurations
#
# Written with Claude Code for @chrisb13 (2026-11-24). Please check carefully.
#
# The regional run directories made by notebook 02 inherit the physics of ACCESS-NRI's regional template.
# For the Coriolis-scheme question we want them to match the global ACCESS-OM3 configurations instead:
# 1/4 -> `dev-MC_25km_jra_ryf`, 1/10 and 1/20 -> `dev-MC_8km_jra_ryf` (local clone `om3_repo`, branches fetched as
# `dev25` / `dev8`). Values are read from that branch's `docs/MOM_parameter_doc.short`, so they are traceable.
#
# Decisions (Chris, 2026-11-24):
# * match parameter-only physics (lists below), incl. MEKE + GM at 1/4 (25 km has them; 8 km has neither);
# * keep the template's equation of state (no TEOS-10; boundaries are potential T / practical S);
# * keep the template's bug fixes (EPBL_MLD_ITER_BUG etc. = False; OM3 keeps them True);
# * include the physics that needs OM3 input files, regridded to the regional grid (nearest ocean point):
#   internal-tide mixing (tideamp, bottom roughness), surface salinity restoring (OM3's absolute-salinity file
#   converted to practical salinity with gsw, since we keep the template EOS), chlorophyll shortwave penetration;
# * timesteps: 1/4 as OM3 25 km (DT 900, DT_THERM 7200, coupling 900 s); 1/10: DT 600, DT_TRACER_ADVECT 1200,
#   DT_THERM 3600; 1/20: DT 300, DT_TRACER_ADVECT 600, DT_THERM 3600 (coupling 600 s). DT_TRACER_ADVECT 1200 for
#   8 km-like physics per the global 8 km tests (access-om3-paper-1 PR #190, Part E); 600 at 1/20 by advective CFL.
# * KD = 8e-6 at ALL resolutions (Chris; dev branches still have 1.5e-5; 8e-6 removed the residual surface heat drift
#   in the global 8 km test, pending PR).

# %% tags=["parameters"]
expt_name = "tasman_ryf_10th"
om3_branch = "dev8"                  # "dev25" for 1/4, "dev8" for 1/10 and 1/20
dt = 600.0
dt_therm = 3600.0
dt_tracer_advect = 1200.0            # 0 -> leave at OM3 value / default (= DT_THERM)
coupling_dt = 600                    # nuopc.runseq coupling step [s]
kd = 8.0e-6                          # Chris 2026-11-24: 8e-6 at all resolutions (0 -> use the OM3 branch value)
base = "/g/data/tm70/cyb561/repos/claude/mom6-idealised-configs/tasman"
om3_repo = base + "/repos/om3-25km-ryf"
include_itides = True
include_salt_restoring = True
include_chl = True

# %%
import re, subprocess
from pathlib import Path
import numpy as np
import xarray as xr
from scipy.spatial import cKDTree

run_dir = Path(f"{base}/rundirs/{expt_name}")
input_dir = Path(f"{base}/inputs/{expt_name}")
git = lambda *a: subprocess.run(["git", "-C", om3_repo, *a], capture_output=True, text=True, check=True).stdout
om3_commit = git("rev-parse", om3_branch).strip()
print(expt_name, "<-", om3_branch, om3_commit)

def parse_short(text):
    d = {}
    for l in text.splitlines():
        l = l.split("!")[0].strip()
        if "=" in l:
            k, v = l.split("=", 1)
            d[k.strip()] = v.strip()
    return d

om3 = parse_short(git("show", f"{om3_branch}:docs/MOM_parameter_doc.short"))
om3_cfg = git("show", f"{om3_branch}:config.yaml")

# %% [markdown]
# ## Parameter-only physics copied from the OM3 branch

# %%
common = ["USE_NEUTRAL_DIFFUSION", "USE_STORED_SLOPES", "USE_VARIABLE_MIXING", "RESOLN_SCALED_KH", "RESOLN_SCALED_KHTH",
          "KH_RES_FN_POWER", "KH_SIN_LAT", "KHTH_USE_EBT_STRUCT", "KHTH_USE_FGNV_STREAMFUNCTION", "FGNV_FILTER_SCALE",
          "SIMPLE_TKE_TO_KD", "BBL_EFFIC", "KV", "MAXTRUNC", "DTBT_RESET_PERIOD", "FRAZIL",
          "BAD_VAL_SSH_MAX", "BAD_VAL_SSS_MAX", "BAD_VAL_SST_MAX", "BAD_VAL_SST_MIN"]
gm_meke = ["USE_MEKE", "MEKE_ALPHA_EADY", "MEKE_ALPHA_RHINES", "MEKE_BGSRC", "MEKE_GMCOEFF", "MEKE_KHMEKE_FAC",
           "MEKE_KHTH_FAC", "MEKE_KHTR_FAC", "MEKE_VISCOSITY_COEFF_KU", "THICKNESSDIFFUSE", "THICKNESSDIFFUSE_FIRST", "KHTR"]
itides = ["INT_TIDE_DISSIPATION", "INT_TIDE_PROFILE", "INT_TIDE_DECAY_SCALE", "KAPPA_ITIDES", "KAPPA_H2_FACTOR",
          "TKE_ITIDE_MAX", "READ_TIDEAMP"]
salt = ["RESTORE_SALINITY", "SRESTORE_AS_SFLUX", "FLUXCONST", "MAX_DELTA_SRESTORE", "ADJUST_NET_SRESTORE_BY_SCALING"]
chl = ["VAR_PEN_SW", "PEN_SW_NBANDS", "CHL_VARNAME"]

keys = common + [k for k in gm_meke if k in om3]          # GM/MEKE only where the branch has them (25 km)
keys += itides if include_itides else []
keys += salt if include_salt_restoring else []
keys += chl if include_chl else []
missing = [k for k in common + (itides if include_itides else []) if k not in om3]
assert not missing, missing
over = {k: om3[k] for k in keys if k in om3}

# settings that point at files / are not plain copies
if include_itides:
    over["TIDEAMP_FILE"] = '"tideamp.nc"'
    over["H2_FILE"] = '"bottom_roughness.nc"'
if include_salt_restoring:
    over["SALT_RESTORE_FILE"] = '"salt_sfc_restore.nc"'
    over["SALT_RESTORE_VARIABLE"] = '"salt"'               # converted to practical salinity below
    over["ADJUST_NET_FRESH_WATER_TO_ZERO"] = "False"        # template sets True; OM3 uses the default (False)
if include_chl:
    over["CHL_FILE"] = '"chl.nc"'
# timesteps and diffusivity
over["DT"] = str(dt)
over["DT_THERM"] = str(dt_therm)
if dt_tracer_advect:
    over["DT_TRACER_ADVECT"] = str(dt_tracer_advect)
if kd:
    over["KD"] = str(kd)
elif "KD" in om3:
    over["KD"] = om3["KD"]
for k, v in over.items():
    print(f"{k:34s} = {v}")

# %% [markdown]
# ## Regrid the OM3 input files onto the regional grid (nearest valid ocean point)

# %%
res_tag = "25km" if om3_branch == "dev25" else "8km"
def om3_input(name):
    hits = [l.strip().lstrip("- ").strip() for l in om3_cfg.splitlines() if l.strip().lstrip("- ").strip().endswith(name)]
    assert len(hits) == 1, (name, hits)
    return hits[0]

hg = xr.open_dataset(input_dir / "hgrid.nc")
tlon, tlat = hg.x.values[1::2, 1::2], hg.y.values[1::2, 1::2]
ny, nx = tlon.shape
pad = 1.0
def nearest(src_lon, src_lat, src_val):
    """Nearest valid source value at each regional T point (source subset to the domain + pad)."""
    lon = np.mod(src_lon, 360.0)
    m = (np.isfinite(src_val) & (lon > tlon.min() - pad) & (lon < tlon.max() + pad)
         & (src_lat > tlat.min() - pad) & (src_lat < tlat.max() + pad))
    tree = cKDTree(np.c_[lon[m], src_lat[m]])
    _, idx = tree.query(np.c_[tlon.ravel(), tlat.ravel()])
    return src_val[m][idx].reshape(ny, nx)

def write(ds, name):
    ds.attrs.update(history=f"regridded (nearest ocean point) to {expt_name} by notebooks/03_match_om3_physics.ipynb",
                    source=f"ACCESS-OM3 {om3_branch} {om3_commit}")
    ds.to_netcdf(input_dir / name, unlimited_dims=[d for d in ["time"] if d in ds.dims])
    print("wrote", input_dir / name)

# FMS time_interp_external needs 1D axes tagged X/Y/T (a first 1/4 run stopped with "couldnt recognize axis atts").
# The regional grid is rectilinear (even spacing), so the T-point longitudes/latitudes are exact 1D axes.
assert np.allclose(tlon, tlon[0][None, :]) and np.allclose(tlat, tlat[:, 0][:, None]), "grid not rectilinear"
lon1, lat1 = tlon[0], tlat[:, 0]
coords = {"lon": ("lon", lon1, {"units": "degrees_east", "axis": "X", "cartesian_axis": "X"}),
          "lat": ("lat", lat1, {"units": "degrees_north", "axis": "Y", "cartesian_axis": "Y"})}
def taxis(t):
    a = dict(t.attrs); a.update(axis="T", cartesian_axis="T")
    return ("time", t.values, a)
if include_itides:
    f = om3_input("tideamp.nc"); src = xr.open_dataset(f)
    v = nearest(src.lon.values, src.lat.values, src.tideamp.isel(time=0).values)
    write(xr.Dataset({"tideamp": (("time", "lat", "lon"), v[None].astype("f4"), src.tideamp.attrs)},
                     coords={**coords, "time": ("time", src.time.values, {"axis": "T", "cartesian_axis": "T"})}), "tideamp.nc")
    f = om3_input("bottom_roughness.nc"); src = xr.open_dataset(f)
    v = nearest(src.lon.values, src.lat.values, src.h2.values)
    write(xr.Dataset({"h2": (("lat", "lon"), v, src.h2.attrs)}, coords=coords), "bottom_roughness.nc")
if include_salt_restoring:
    import gsw
    f = om3_input("salt_sfc_restore.nc"); src = xr.open_dataset(f, decode_times=False)
    LON, LAT = np.meshgrid(src.lon.values, src.lat.values)
    sa = np.stack([nearest(LON, LAT, np.where(src.asalt.values[t] > 1e19, np.nan, src.asalt.values[t]))
                   for t in range(src.sizes["time"])])
    sp = gsw.SP_from_SA(sa, 0.0, tlon[None], tlat[None])    # absolute -> practical salinity at the surface
    print(f"salt restoring: SA mean {np.nanmean(sa):.3f} -> SP mean {np.nanmean(sp):.3f}")
    write(xr.Dataset({"salt": (("time", "lat", "lon"), sp.astype("f4"),
                               {"long_name": "practical salinity for surface restoring (from OM3 asalt via gsw)",
                                "units": "1e-3"})},
                     coords={**coords, "time": taxis(src.time)}), "salt_sfc_restore.nc")
if include_chl:
    f = om3_input("chl_globcolour_monthly_clim.nc"); src = xr.open_dataset(f, decode_times=False)
    c = np.stack([nearest(src.lon.values, src.lat.values, np.where(src.CHL.values[t] < 0, np.nan, src.CHL.values[t]))
                  for t in range(src.sizes["time"])])
    write(xr.Dataset({"CHL": (("time", "lat", "lon"), c.astype("f4"), {"long_name": "chlorophyll-a", "units": "mg m-3"})},
                     coords={**coords, "time": taxis(src.time)}), "chl.nc")

# %% [markdown]
# ## Boundary files: label the cycled year with the model calendar (NO_LEAP)
#
# regional-mom6 writes `calendar = "gregorian"` on the boundary time axis; the RYF run uses NO_LEAP, so leap years
# (e.g. 1904) could break the yearly cycling (time:modulo). Set the calendar attribute to "noleap".

# %%
import netCDF4
for f in sorted(input_dir.glob("forcing_obc_segment_*.nc")):
    with netCDF4.Dataset(f, "r+") as ds:
        ds["time"].calendar = "noleap"
        print(f.name, ds["time"].units, ds["time"].calendar, getattr(ds["time"], "modulo", None), ds.dimensions["time"].size)

# %% [markdown]
# ## Write the MOM_override block, remove template lines that become unused, set the coupling step

# %%
begin, end = "! === Physics matched to ACCESS-OM3 (notebook 03) ===", "! === End physics matched to ACCESS-OM3 ==="
txt = (run_dir / "MOM_override").read_text()
txt = re.sub(re.escape(begin) + r".*?" + re.escape(end) + r"\n", "", txt, flags=re.S)
# drop the user-section DT / DT_THERM lines written by notebook 02 (now set here); keep CFL_TRUNCATE_START
txt = re.sub(r"^#override (DT|DT_THERM) = .*\n", "", txt, flags=re.M)
block = [begin, f"! from access-om3-configs {om3_branch} ({om3_commit[:7]}) docs/MOM_parameter_doc.short + decisions above"]
block += [f"#override {k} = {v}" for k, v in over.items()] + [end]
marker = "! === User added overrides below ===\n"
txt = txt.replace(marker, marker + "\n".join(block) + "\n")
(run_dir / "MOM_override").write_text(txt)

# FATAL_UNUSED_PARAMS = True: parameters in MOM_input that the new physics no longer reads must go
mi = (run_dir / "MOM_input").read_text()
unused = (["PEN_SW_SCALE", "PEN_SW_FRAC"] if include_chl else [])
for k in unused:
    mi = re.sub(rf"^({k}\s*=)", r"! (unused with OM3 physics, notebook 03) \1", mi, flags=re.M)
(run_dir / "MOM_input").write_text(mi)

rs = (run_dir / "nuopc.runseq").read_text()
rs = re.sub(r"^@\d+", f"@{coupling_dt}", rs, count=1, flags=re.M)
(run_dir / "nuopc.runseq").write_text(rs)
print((run_dir / "MOM_override").read_text())
print(rs.splitlines()[1])
print(subprocess.run(["git", "-C", str(run_dir), "status", "--short"], capture_output=True, text=True).stdout)
