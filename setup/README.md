# How tasman_ryf_20th was made (written with Claude Code, 2026-11-24)
Repeat-year-forcing (RYF9091) regional ACCESS-rOM3 configuration of the Tasman Sea (145-180E, 48-25S) for the
Coriolis-scheme test (control: SADOURNY75_ENSTRO + BOUND_CORIOLIS, as ACCESS-OM3).
1. `01b_cut_om2_ryf.ipynb`: one year (2090) of ACCESS-OM2-01 01deg_jra55v13_ryf9091 daily IC/OBC, relabelled 1900 (PBS `cut_om2_ryf.pbs`).
2. `02_setup_tasman_ryf_20th.ipynb`: regional-mom6 1.0.4 + access-om3-configs M_regional_template 427ba02; JRA55-do RYF
   atmosphere/runoff from dev-MC_25km_jra_ryf f05e442 (PBS `setup.pbs`).
3. `03_match_om3_physics_ryf_20th.ipynb`: physics matched to ACCESS-OM3 dev-MC_8km_jra_ryf, KD 8e-6, timesteps, regridded
   tideamp/bottom roughness/salt restoring/chlorophyll, OBC calendar noleap.
Runs: `payu_run.pbs` (g40 copyq wrapper: payu setup/sweep/run). Sources of the notebooks: `*.py` (py2nb.py).
