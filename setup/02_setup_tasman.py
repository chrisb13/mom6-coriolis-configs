# %% [markdown]
# # Tasman Sea hierarchy, step 2: set up one ACCESS-rOM3 (regional MOM6) configuration
#
# Written with Claude Code for @chrisb13 (2026-11-24). Please check carefully.
#
# This notebook is run once per resolution (1/4, 1/10, 1/20) with papermill. The executed copies
# in `notebooks/executed/` are the provenance record for each configuration.
#
# It follows ACCESS-NRI's / COSIMA's `regional-mom6` demo `demos/ACCESS-rOM3-demo.ipynb`
# (regional-mom6 1.0.4) and the ACCESS-NRI template branch `M_regional_template` of
# access-om3-configs (ACCESS-OM3 2026.05.004, ERA5 atmosphere, JRA55-do runoff).
# Differences from the demo:
# * repeat-year forcing (RYF9091, as the ACCESS-OM3 RYF configurations): one cycled year of initial and boundary
#   conditions from the ACCESS-OM2-01 RYF9091 run (B grid; cut by notebook 01b), and the JRA55-do RYF atmosphere and
#   runoff of access-om3-configs `dev-MC_25km_jra_ryf` (f05e442; forcing files identical to release and dev-MC_8km_jra_ryf) instead of the template's ERA5 (step 6);
# * the template is cloned from a local copy (compute nodes have no internet), so `setup_rOM3(overwrite=False)`;
# * run settings for NCI project g40 (bonus queue), timestep, run length and lighter diagnostics are
#   set after `setup_rOM3`.

# %% tags=["parameters"]
expt_name = "tasman_ryf_10th"
resolution = 0.1                 # degrees (zonal); meridional spacing scaled to give square cells
dt = 600.0                       # baroclinic timestep [s]
dt_therm = 1200.0                # thermodynamic timestep [s]
ncpus = 416                      # total PEs (multiple of 104 for normalsr)
coupler_ncpus = 16               # PEs for mediator / datm / drof (ocean gets the rest)
walltime = "03:00:00"
months_per_run = 12              # stop_n = restart_n (months)
longitude_extent = [145, 180]
latitude_extent = [-48, -25]
date_range = ["1900-01-01 00:00:00", "1901-01-01 00:00:00"]   # one repeat year (cycled)
number_vertical_layers = 75
layer_thickness_ratio = 25
depth = 6000
minimum_depth = 10
base = "/g/data/tm70/cyb561/repos/claude/mom6-idealised-configs/tasman"
raw_dir = base + "/raw/om2-01-ryf9091_y2090"
template = base + "/repos/regional-template"      # access-om3-configs M_regional_template (local clone)
bathymetry_path = "/g/data/ik11/inputs/GEBCO_2022/GEBCO_2022.nc"
project = "g40"
n_workers = 24
input_dir_name = ""              # default: expt_name. Set to write a separate input dir
run_dir_name = ""                # default: expt_name. Set to a scratch name to avoid touching a live run directory
end_date = ""                    # optional override of date_range[1], e.g. "2020-01-01" (qsub -v cannot pass lists)
start_date = ""                  # optional override of date_range[0], e.g. "1900-01-01"
forcing = "JRA55do_RYF"          # "JRA55do_RYF" (OM3 repeat-year forcing, step 6); "ERA5" would keep the template's forcing
ryf_config = base + "/repos/om3-25km-ryf"   # access-om3-configs dev-MC_25km_jra_ryf @ f05e442 (local clone): RYF streams

# %%
import os, subprocess, shutil, time
from pathlib import Path
import numpy as np
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import regional_mom6 as rmom6
from dask.distributed import Client

print("regional-mom6", rmom6.__version__)
client = Client(n_workers=n_workers, threads_per_worker=2, local_directory=os.environ.get("TMPDIR"))

input_dir = Path(f"{base}/inputs/{input_dir_name or expt_name}")
run_dir = Path(f"{base}/rundirs/{run_dir_name or expt_name}")
if end_date:
    date_range = [date_range[0], f"{end_date} 00:00:00"]
if start_date:
    date_range = [f"{start_date} 00:00:00", date_range[1]]
ryf = forcing == "JRA55do_RYF"
print("forcing:", forcing)
print("date range:", date_range)
print("input dir:", input_dir, "| run dir:", run_dir)
lab = Path(f"{base}/lab")
input_dir.mkdir(parents=True, exist_ok=True)
lab.mkdir(parents=True, exist_ok=True)
t_start = time.time()

# %% [markdown]
# ## Run directory from the ACCESS-NRI template (local clone, so its commit is recorded)

# %%
if not run_dir.exists():
    subprocess.run(["git", "clone", "-q", template, str(run_dir)], check=True)
tmpl_commit = subprocess.run(["git", "-C", str(run_dir), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
print("template commit:", tmpl_commit)

# %% [markdown]
# ## Step 1: define the experiment (grids)

# %%
expt = rmom6.experiment(
    longitude_extent=longitude_extent,
    latitude_extent=latitude_extent,
    date_range=date_range,
    resolution=resolution,
    hgrid_type="even_spacing",
    number_vertical_layers=number_vertical_layers,
    layer_thickness_ratio=layer_thickness_ratio,
    depth=depth,
    minimum_depth=minimum_depth,
    tidal_constituents=[],
    mom_run_dir=str(run_dir),
    mom_input_dir=str(input_dir),
    boundaries=["north", "south", "east", "west"],
    expt_name=expt_name,
    repeat_year_forcing=ryf,     # True: boundary time axis gets a 'modulo' attribute, so MOM6 cycles the year
)
nx, ny = expt.hgrid.nx.size // 2, expt.hgrid.ny.size // 2
print(f"grid: {nx} x {ny} = {nx*ny} columns, {number_vertical_layers} levels")

# %% [markdown]
# ## Step 2: bathymetry (GEBCO 2022)

# %%
t0 = time.time()
expt.setup_bathymetry(bathymetry_path=bathymetry_path,
                      longitude_coordinate_name="lon", latitude_coordinate_name="lat",
                      vertical_coordinate_name="elevation")
print(f"bathymetry done in {time.time()-t0:.0f} s")
fig, ax = plt.subplots(figsize=(8, 6))
expt.bathymetry.depth.where(expt.bathymetry.mask).plot(ax=ax)
ax.set_title(f"{expt_name}: bathymetry")
fig.savefig(input_dir / "bathymetry.png", dpi=80)

# %% [markdown]
# ## Step 3: initial and boundary conditions from ACCESS-OM2-01 (B grid)

# %%
ocean_varnames = {"time": "time", "yh": "yt_ocean", "xh": "xt_ocean", "xq": "xu_ocean", "yq": "yu_ocean",
                  "zl": "st_ocean", "eta": "eta_t", "u": "u", "v": "v",
                  "tracers": {"salt": "salt", "temp": "temp"}}
t0 = time.time()
expt.setup_initial_condition(raw_dir + "/ic_unprocessed.nc", ocean_varnames, arakawa_grid="B")
print(f"initial condition done in {time.time()-t0:.0f} s")
t0 = time.time()
expt.setup_ocean_state_boundaries(Path(raw_dir), ocean_varnames, arakawa_grid="B")
print(f"boundaries done in {time.time()-t0:.0f} s")

# %%
fig, ax = plt.subplots(1, 3, figsize=(18, 5))
expt.init_tracers.temp.isel(zl=0).where(expt.bathymetry.mask).plot(ax=ax[0], cmap="plasma")
expt.init_tracers.salt.isel(zl=0).where(expt.bathymetry.mask).plot(ax=ax[1])
expt.init_eta[list(expt.init_eta.data_vars)[0]].where(expt.bathymetry.mask).plot(ax=ax[2], cmap="RdBu_r")
fig.savefig(input_dir / "initial_conditions.png", dpi=70)

# %% [markdown]
# ## Step 4: rOM3 run directory (mesh files, MOM_override, nuopc.runconfig, config.yaml)

# %%
expt.setup_rOM3(ncpus=ncpus, coupler_ncpus=coupler_ncpus, mask_land_cpus=True, overwrite=False)

# %% [markdown]
# ## Step 5: settings for this hierarchy (project, laboratory, timestep, run length, diagnostics)

# %%
from ruamel.yaml import YAML
yaml = YAML(); yaml.preserve_quotes = True; yaml.indent(mapping=4, sequence=4, offset=4); yaml.width = 4096
cfg_path = run_dir / "config.yaml"
cfg = yaml.load(cfg_path.read_text())
cfg["project"] = project
cfg["laboratory"] = str(lab)
cfg["queue"] = "normalsr"
cfg["walltime"] = walltime
cfg["jobname"] = expt_name
cfg["mem"] = f"{(ncpus // 104) * 500}GB"
cfg["storage"] = {"gdata": ["tm70", "vk83", "qv56", "av17"]}
with open(cfg_path, "w") as f:
    yaml.dump(cfg, f)

# MOM_override: user section (kept above the block regional-mom6 writes)
# CFL_TRUNCATE_START: the template ramps the truncation CFL limit from 0 to 0.5 over 2 h with MAXTRUNC = 0, so
# the strong EAC from the OM2 initial state (CFL ~0.09 at t=0) was truncated during the ramp and the run stopped
# after day 1 (found in an earlier 1/10 test). Start the ramp at 0.2 instead.
user = (f"#override DT = {dt}\n"
        f"#override DT_THERM = {dt_therm}\n"
        f"#override CFL_TRUNCATE_START = 0.2\n")
txt = (run_dir / "MOM_override").read_text()
marker = "! === User added overrides below ===\n"
if "#override DT =" not in txt:
    txt = txt.replace(marker, marker + user)
(run_dir / "MOM_override").write_text(txt)

# run length
rc = (run_dir / "nuopc.runconfig").read_text().splitlines(keepends=True)
for i, l in enumerate(rc):
    for key in ("stop_n", "restart_n"):
        if l.strip().startswith(key + " "):
            rc[i] = f"     {key} = {months_per_run}\n"
(run_dir / "nuopc.runconfig").write_text("".join(rc))

# diagnostics: keep daily 2D surface fields; make the 3D fields monthly means (daily 3D at fine resolution is several GB per model day)
dt_txt = (run_dir / "diag_table").read_text()
lines = []
for l in dt_txt.splitlines():
    if ".3d." in l:
        l = l.replace("1day.mean", "1mon.mean").replace('1, "days", 1, "days"', '1, "months", 1, "days"')
    lines.append(l)
extra = ['"access-om3.mom6.2d.SSU_SSV.1day.mean.%4yr-%2mo", 1, "days", 1, "days", "time", 1, "months"',
         '"ocean_model", "SSU", "ssu", "access-om3.mom6.2d.SSU_SSV.1day.mean.%4yr-%2mo", "all", "average", "none", 2',
         '"ocean_model", "SSV", "ssv", "access-om3.mom6.2d.SSU_SSV.1day.mean.%4yr-%2mo", "all", "average", "none", 2']
(run_dir / "diag_table").write_text("\n".join(lines + extra) + "\n")
print((run_dir / "diag_table").read_text()[-2500:])

# %%
# %% [markdown]
# ## Step 6 (RYF only): swap the template's ERA5 atmosphere for ACCESS-OM3's JRA55-do repeat-year forcing
#
# Taken from access-om3-configs `dev-MC_25km_jra_ryf` @ f05e442 (local clone `ryf_config`): datm/drof streams
# (`RYF.*.1990_1991.nc`, JRA-55 RYF v1-6, taxmode cycle), `datamode = "JRA55do"`, NO_LEAP calendar, and the
# matching input directories. The regional domain has no sea ice (it stops at 48S), so no CICE is needed.

# %%
if ryf:
    import re, f90nml
    for f in ["datm.streams.xml", "drof.streams.xml"]:
        shutil.copy(Path(ryf_config) / f, run_dir / f)
    nml = f90nml.read(run_dir / "datm_in")
    nml["datm_nml"]["datamode"] = "JRA55do"
    nml.write(run_dir / "datm_in", force=True)
    rc = (run_dir / "nuopc.runconfig").read_text()
    rc = re.sub(r"(\n\s*calendar = )\S+", r"\1NO_LEAP", rc)
    (run_dir / "nuopc.runconfig").write_text(rc)
    ryf_cfg = yaml.load((Path(ryf_config) / "config.yaml").read_text())
    jra = [i for i in ryf_cfg["input"] if "JRA55do-datm-ESMFmesh" in i or "JRA55do-drof-ESMFmesh" in i or "/JRA-55/RYF/" in i]
    cfg = yaml.load(cfg_path.read_text())
    cfg["input"] = [str(input_dir)] + jra
    cfg["storage"] = {"gdata": ["tm70", "vk83"]}
    with open(cfg_path, "w") as f:
        yaml.dump(cfg, f)
    print("RYF inputs:", cfg["input"])
    print([l.strip() for l in (run_dir / "nuopc.runconfig").read_text().splitlines() if "calendar" in l or "start_ymd" in l])
    print((run_dir / "datm_in").read_text())

# %%
# (changes are committed, signed, from the login/session node afterwards; not here)
print(subprocess.run(["git", "-C", str(run_dir), "status", "--short"], capture_output=True, text=True).stdout)
for f in ["config.yaml", "MOM_override", "nuopc.runconfig"]:
    print(f"===== {f}"); print((run_dir / f).read_text())

# %%
print(f"setup of {expt_name} took {(time.time()-t_start)/60:.1f} min")
for f in sorted(input_dir.glob("*.nc")):
    print(f"{f.name:45s} {f.stat().st_size/1e6:10.1f} MB")
client.close()
