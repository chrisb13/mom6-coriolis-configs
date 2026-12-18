# MOM6 Coriolis-scheme configurations

Model configurations behind the decoding-om3 page **Coriolis in MOM6** (which `CORIOLIS_SCHEME` to use, and does
it matter?). Each config branch is one runnable payu configuration; the scheme tests are made from them with the
[ACCESS Experiment Generator](https://github.com/ACCESS-NRI/access-experiment-generator) using the YAML files in
`experiment-generator/`. The analysis and figure scripts live with the page in
[decoding-om3](https://github.com/ACCESS-Community-Hub/decoding-om3) (`documentation/docs/pages/mom6/coriolis-in-mom6/`).

| Branch / source | What it is | Page section | Sweep |
|---|---|---|---|
| `toy-8x8` (bc3487d) | 8×8 one-layer ocean, one 1 s step | §3 tiny ocean | `toy_all.yaml` |
| `gyre` (4bf7dd0) | wind-driven single gyre, 25 km, 180 days | §4 warm-up | `gyre_schemes.yaml`, `gyre_nodrag.yaml`, `gyre_munk.yaml` |
| `jet` (1946ba7) | Phillips two-layer jet, 10 / 40 km, 400 days | §5 main experiment | `jet.yaml` |
| ACCESS-Community-Hub/anu-tub @ e413708 | idealised 0.25° sector ocean, 5-yr spin-up then branches | §6 eddies | `anu_tub_spinup.yaml`, then `anu_tub_branches.yaml` (+ `scripts/perturb_restart.py`) |
| `tasman-ryf-4th` (0cbb9e6), `tasman-ryf-10th` (cd65d8e), `tasman-ryf-20th` (6312cdf) | Tasman Sea regional ACCESS-OM3, 1/4°, 1/10°, 1/20°, RYF; 10-yr spin-up then branches (1/4° and 1/10° 1910-1919, 1/20° 1910-1913; 1/4° also ARAKAWA_LAMB81 and WENOVI5TH_PV_ENSTRO) | §6 Tasman | `tasman_ryf_<res>.yaml` (+ `scripts/perturb_restart.py --ocean-only`); full sequence in `experiment-generator/README-tasman.md`; inputs are generated (`setup/` on each branch), not stored |
| `om3-25km-ryf` (d4d1616) = ACCESS-Community-Hub/access-om3-experiments `MC_25km_jra_ryf+wombatlite-test5.1-5c6ad028` @ 880ef40 + run bookkeeping | global ACCESS-OM3 25 km, RYF, WOMBATlite; branches from that experiment's year-20 restart (1920), whose own years 1920-1924 are the ENSTRO control | §6 global 25 km | `om3_25km_ryf.yaml` (+ `scripts/perturb_restart.py --ocean-only` on the tiled restart); `om3_25km_weno7v.yaml` (WENO7V + KE_UP3, with and without horizontal viscosity, after Zhang et al. 2026; same start and years); `om3-25km-ryf-check` = 1-month bit-for-bit reproduction check |

### Film "Why the spin matters" (Decoding MOM6 part 0): what if the Earth spun the other way?

| Branch / source | What it is | Sweep |
|---|---|---|
| `double-gyre` (03eadc2) | MOM6-examples double gyre, 44×40, 2 layers, 30 years | `double_gyre_spin.yaml`: OMEGA reversed and 1/1000; in a browser: `codespaces/spin.sh` on branch `codespaces` |
| `om3-25km-ryf-movie` (ff65504) = `om3-25km-ryf` + movie diagnostics, WOMBATlite off, Cascade Lake executable | global ACCESS-OM3 25 km, RYF, from the base experiment's 1915 restart; its own 1915-1924 is the control | `om3_25km_spin.yaml`: OMEGA reversed and 1/1000, sea-ice Coriolis off (as run: `om3-25km/as-run/om3_25km_spin.yaml`) |

Configurations that already exist elsewhere (ANU-TUB) are not copied here: the sweep branches from the
upstream repository at a fixed commit and changes only the Coriolis settings (plus, for ANU-TUB, the executable and
run bookkeeping). Runs that branch from a spun-up state take the restart directory as a placeholder in the YAML.

Working on this repository with an AI agent, or reviewing it: see `AGENTS.md`.

## How to reproduce a sweep

On NCI Gadi (the Experiment Generator needs internet, so use `copyq` or a login node):

```bash
module use /g/data/vk83/modules && module load payu
cd experiment-generator
# 1. set test_path in the YAML to a directory of your own
# 2. generate the branches and start every run (payu submits the model jobs):
qsub -v YAML=$PWD/jet.yaml,NAME=coriolis_jet pbs/gen_and_run.pbs
```
Add `NRUNS=<n>` to run n segments per branch, and `BRANCHES="..."` to run only some branches (each sweep's header gives
the exact `qsub` lines used).

**Laboratory.** payu uses its default laboratory, `/scratch/$PROJECT/$USER/<model>` (archive, work and `input/`),
unless the config's `config.yaml` sets `laboratory:`. Inputs given as relative paths are looked up under its `input/`.
To use another laboratory, commit a `laboratory:` line on the config branch first: the Experiment Generator's
`lab_path` option is applied when it clones but not when it re-checks out the control branch (generator 8cbec23).

Executable for the MOM6-only cases: `mom6-solo` from `access-om3/2026.05.004` (MOM6 `d11a149`), `normalsr` queue.

Written with Claude Code; hosted on a personal account for now (to move to ACCESS-Community-Hub later).
