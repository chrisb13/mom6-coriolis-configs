# How tasman_ryf_20th was made (written with Claude Code, 2026-11-24)
Repeat-year-forcing (RYF9091) regional ACCESS-rOM3 configuration of the Tasman Sea (145-180E, 48-25S) for the
Coriolis-scheme test (control: SADOURNY75_ENSTRO + BOUND_CORIOLIS, as ACCESS-OM3).
1. `01b_cut_om2_ryf.ipynb`: one year (2090) of ACCESS-OM2-01 01deg_jra55v13_ryf9091 daily IC/OBC, relabelled 1900 (PBS `cut_om2_ryf.pbs`).
2. `02_setup_tasman_ryf_20th.ipynb`: regional-mom6 1.0.4 + access-om3-configs M_regional_template 427ba02; JRA55-do RYF
   atmosphere/runoff from dev-MC_25km_jra_ryf f05e442 (PBS `setup.pbs`).
3. `03_match_om3_physics_ryf_20th.ipynb`: physics matched to ACCESS-OM3 dev-MC_8km_jra_ryf, KD 8e-6, timesteps, regridded
   tideamp/bottom roughness/salt restoring/chlorophyll, OBC calendar noleap.
Runs: `payu_run.pbs` (g40 copyq wrapper: payu setup/sweep/run). Sources of the notebooks: `*.py` (py2nb.py).

## Reproducing this configuration (portable commit, 2026-12-02)

The commits below this one are exactly what ran (absolute paths of the original Gadi set-up). This commit only makes
the branch portable: `config.yaml` takes its inputs from `<laboratory>/input/tasman_ryf_20th` and has no project or
laboratory line; the PBS wrappers take `TASMAN_DIR`. The `.py` notebook sources are unchanged: every path in them is a
papermill parameter, passed by the wrappers. Needs NCI Gadi with access to cj50 (ACCESS-OM2-01 RYF output), ik11
(GEBCO 2022), xp65 (analysis3) and vk83 (ACCESS-OM3, payu).

1. Working directory and tools:
   ```bash
   export TASMAN_DIR=/g/data/<project>/$USER/tasman && mkdir -p $TASMAN_DIR/{repos,notebooks,raw,inputs,rundirs} && cd $TASMAN_DIR
   git clone git@github.com:ACCESS-NRI/access-om3-configs.git repos/regional-template && git -C repos/regional-template fetch origin 427ba02be60bec0bd4e16bd99be115a4dabe73ac && git -C repos/regional-template checkout 427ba02
   git clone git@github.com:ACCESS-NRI/access-om3-configs.git repos/om3-25km-ryf
   git -C repos/om3-25km-ryf fetch origin f05e4424931e949c24a67f2b5c821f042f1b7981 b1e78f0571f0ea107970566630f4fd1cbc51280f
   git -C repos/om3-25km-ryf branch dev25 f05e442 && git -C repos/om3-25km-ryf branch dev8 b1e78f0   # dev-MC_25km / dev-MC_8km_jra_ryf as used
   module use /g/data/xp65/public/modules && module load conda/analysis3-26.10
   python -m venv --system-site-packages venv-rmom6 && venv-rmom6/bin/pip install regional-mom6==1.0.4
   for nb in 01b_cut_om2_ryf 02_setup_tasman 03_match_om3_physics; do
     python <this branch>/setup/py2nb.py <this branch>/setup/$nb.py notebooks/$nb.ipynb; done
   ```
2. Initial and boundary conditions (once for all resolutions): `qsub -P <project> -v TASMAN_DIR=$TASMAN_DIR setup/cut_om2_ryf.pbs`
3. Grid, bathymetry, IC/OBC, payu config:
   `qsub -P <project> -v TASMAN_DIR=$TASMAN_DIR,EXPT=tasman_ryf_20th,PARAMS="-p resolution 0.05 -p dt 300.0 -p dt_therm 600.0 -p ncpus 1664 -p coupler_ncpus 52 -p walltime 04:45:00 -p months_per_run 6 -p start_date 1900-01-01 -p end_date 1901-01-01 -p forcing JRA55do_RYF" setup/setup.pbs`
   (1/20: the executed notebook shows months_per_run 12; the segment length was set to 6 months by hand before
   the first commit, because a 1/20 year does not fit the 5 h walltime limit. Passing 6 here gives the same config.)
4. Physics matched to ACCESS-OM3 (KD 8e-6):
   `qsub -P <project> -v TASMAN_DIR=$TASMAN_DIR,EXPT=tasman_ryf_20th,PARAMS="-p om3_branch dev8 -p dt 300.0 -p dt_therm 3600.0 -p dt_tracer_advect 600.0 -p coupling_dt 600" setup/match.pbs`
5. Check: the inputs in `$TASMAN_DIR/inputs/tasman_ryf_20th` should have the md5 sums recorded in this branch's
   `manifests/input.yaml`, and `$TASMAN_DIR/rundirs/tasman_ryf_20th` should differ from this branch only in paths
   (`git diff --stat` between them). The executed notebooks in `setup/` are the original runs, with their output.
6. Spin-up (10 model years, 1900-1909): copy or link `$TASMAN_DIR/inputs/tasman_ryf_20th` to `<laboratory>/input/tasman_ryf_20th`, then
   from a clone of this branch `payu run -n 20` (segments of 6 months).
   The Coriolis branches start from the end of the spin-up: see `experiment-generator/README-tasman.md` on `main`.
