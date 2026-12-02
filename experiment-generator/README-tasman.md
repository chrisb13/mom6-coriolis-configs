# Tasman Sea regional runs (1/4°, 1/10°, 1/20°): how they were made and how to repeat them

Regional ACCESS-OM3 (MOM6 + CMEPS data atmosphere/runoff) of the Tasman Sea, 145–180°E, 48–25°S, under the JRA55-do
repeat-year forcing RYF9091, at three resolutions. Control physics = ACCESS-OM3 (`SADOURNY75_ENSTRO` +
`BOUND_CORIOLIS`); 1/4° matched to `dev-MC_25km_jra_ryf`, 1/10° and 1/20° to `dev-MC_8km_jra_ryf`, `KD` = 8e-6.
The question: does switching the Coriolis scheme to `SADOURNY75_ENERGY` change the eddying ocean by more than
a 1e-6 °C temperature perturbation does?

Written with Claude Code (2026-12-02). Needs NCI Gadi (projects cj50, ik11, xp65, vk83 for inputs and software).

## The experiment in one table

| Stage | What | Where it is defined |
|---|---|---|
| 1. Inputs + config | grid, GEBCO bathymetry, IC/OBC from one year of ACCESS-OM2-01 RYF9091, physics matched to OM3 | branch `tasman-ryf-<res>`, `setup/` (notebooks + PBS + README) |
| 2. Spin-up | ENSTRO control, 1900–1909 (10 years) | branch `tasman-ryf-<res>`, `payu run` |
| 3. Spin-up check | annual-mean domain KE: two years in a row < 5% change | `scripts/tasman_ke_check.py` |
| 4. Noise restarts | end-1909 restart + N(0, 1e-6 °C) on ocean `Temp`, seeds 1 and 2 | `scripts/perturb_restart.py ... --ocean-only` |
| 5. Branches | enstro (continuation), energy, noise1, noise2; 1910–1913 | `tasman_ryf_<res>.yaml` + `pbs/gen_and_run.pbs` |

## Steps

1. **Build each configuration and its inputs** (`setup/README.md` on branch `tasman-ryf-<res>`): three PBS jobs
   (cut OM2 IC/OBC once; set up the grid/forcing; match physics). The executed notebooks in `setup/` are the
   original runs with their output; `manifests/input.yaml` on the branch has the md5 of every input file, to check
   regenerated inputs against.
2. **Spin up** 10 model years from a clone of `tasman-ryf-<res>`: `payu run -n 10` (1/4°, 1/10°: 12-month segments)
   or `payu run -n 20` (1/20°: 6-month segments, a 1/20° year does not fit the 5 h walltime limit).
   Cost on `normalsr` (Sapphire Rapids): 1/4° ~0.5 h per model year on 104 cores; 1/10° ~1.5 h on 416; 1/20° ~3.7 h on 1664.
3. **Check the spin-up**: `python scripts/tasman_ke_check.py <archive> --plot ke.png`.
4. **Noise restarts** from the end-1909 restart (`restart009` for 1/4° and 1/10°, `restart019` for 1/20°; dated 1910-01-01):
   ```bash
   python scripts/perturb_restart.py <archive>/tasman_ryf_4th/restart009 <dir>/tasman_ryf_4th-end1909-pert1 1 --ocean-only
   python scripts/perturb_restart.py <archive>/tasman_ryf_4th/restart009 <dir>/tasman_ryf_4th-end1909-pert2 2 --ocean-only
   ```
   What this does, in plain terms: every ocean grid cell's temperature in the restart gets its own random change,
   drawn from a normal distribution with mean 0 and standard deviation 10⁻⁶ °C (largest change about 5×10⁻⁶ °C).
   Nothing else changes: not salinity, velocities, sea level, land, or the other components' restarts. The seed
   (1 or 2) makes it repeatable: the same seed gives the same restart, bit for bit. To check a perturbed restart:
   ```bash
   python scripts/check_perturbation.py <archive>/tasman_ryf_4th/restart009 <dir>/tasman_ryf_4th-end1909-pert1
   ```
   It lists every file and variable that differs (expected: only `Temp`) and the size of the change.
   `--ocean-only` matters: ACCESS-OM3 restarts carry a checksum per field, which MOM6 checks over the processor
   tiles it keeps (all-land tiles are dropped by the mask table). The script rewrites `Temp`'s checksum; land must
   stay 0 for that checksum to be the one MOM6 computes.
5. **Generate and run the branches**: fill in `RESTART_DIR`, `PERT_DIR1/2` and `test_path` in `tasman_ryf_<res>.yaml`, then
   `qsub -P <project> -v YAML=$PWD/tasman_ryf_4th.yaml,NAME=coriolis_ryf_4th,NRUNS=4 pbs/gen_and_run.pbs`
   (`NRUNS=8` for 1/20°). If a chain's first segment fails, fix the cause and use `pbs/resume_branches.pbs`.

## What actually happened (2026-11-24 to 2026-12-02)

* Configs built and the controls spun up 24–27 Nov (from a session in another directory; moved here 2 Dec, paths
  updated in commit "Move tasman/ to decodingmom6-coriolis"). All three reached 10 years with no truncations.
* KE criterion: 2% at first, relaxed to 5% by Chris on 25 Nov. At 5% all three pass at the end of 1905, but 1/10° then
  jumps +9.9% in 1907; Chris chose to branch at the end of the full 10-year spin-up (end-1909) instead.
* 2 Dec, attempt 1 (branch at end-1905): generator failed (the run dirs tracked payu's `archive` symlink; fixed by
  commit "Stop tracking the payu archive symlink"). Attempt 2 generated correctly; its 9 jobs were held and then
  deleted unrun when the branch point moved to end-1909.
* 2 Dec, end-1909: enstro and energy started normally. The six noise runs (two per resolution) first failed at start-up
  (`MOM_restart(restore_state): Checksum of input field Temp ... does not match`): the perturbation changed `Temp`
  but not its checksum attribute. Fixed in `perturb_restart.py` (`--ocean-only` + checksum rewrite), restarts
  regenerated, chains restarted with `resume_branches.pbs`. Error logs of the failed attempt are kept in each noise
  archive's `error_logs/`.
* 2 Dec–3 Dec: 1/4° and 1/10° extended to 1919 (all four members, `payu run` continued in the same worktrees).
* 3 Dec: two more 1/4° members from the same end-1909 restart, run to 1913 and then (like the others) to 1919: `ARAKAWA_LAMB81` (conserves energy and
  enstrophy) and `WENOVI5TH_PV_ENSTRO` (upwind-biased PV), `BOUND_CORIOLIS` left on as in OM3. Generated from a separate
  sweep (`tasman/as-run/coriolis_ryf_4th_x.yaml`) so the already-run branches were not touched; the portable
  `tasman_ryf_4th.yaml` now lists all five 1/4° scheme/noise members.
* The exact files used are in `tasman/as-run/` (absolute paths of the original Gadi set-up). The run record (every
  archive: config commit, restart source and hash, seed, years, job IDs) is generated by `scripts/tasman_run_record.py`.
