# AGENTS.md — notes for AI coding agents (and humans) working on this repository

This repository holds the model configurations and run recipes behind the page **Coriolis in MOM6** in
[decoding-om3](https://github.com/ACCESS-Community-Hub/decoding-om3) (`documentation/docs/pages/mom6/coriolis-in-mom6/`).
The page holds the text, the analysis scripts (`scripts/`), the small data files the figures are drawn from (`data/`)
and the frozen figures. This repository holds everything needed to *make the model runs* those scripts read.
Read `README.md` first; this file adds what an agent needs to work safely and to review.

## The question, in one paragraph

MOM6 offers several discretisations of the Coriolis term (`CORIOLIS_SCHEME`). ACCESS-OM3 uses
`SADOURNY75_ENSTRO` (+ `BOUND_CORIOLIS`); MOM6's default is `SADOURNY75_ENERGY`. The page checks the formulas
(Lean proofs, the source text, a one-step toy run), then asks whether the choice changes the simulated ocean:
idealised cases (gyre, jet), an idealised 0.25° basin (ANU-TUB), the Tasman Sea at 1/4°, 1/10° and 1/20°, and global
ACCESS-OM3 at 25 km. For the eddying runs a scheme effect only counts if it is larger than the spread of *noise
members*: ENSTRO restarted with 10⁻⁶ °C random noise added to temperature (see below).

## Layout

| Where | What |
|---|---|
| branch `toy-8x8`, `gyre`, `jet` | MOM6-solo configurations (one branch = one runnable payu configuration) |
| branches `tasman-ryf-{4th,10th,20th}` | Tasman Sea regional ACCESS-OM3. Full history as run (absolute Gadi paths) + a final commit that only makes it portable. `setup/` holds the notebooks that generated the inputs |
| branch `om3-25km-ryf` | global ACCESS-OM3 25 km = `MC_25km_jra_ryf+wombatlite-test5.1-5c6ad028` (ACCESS-Community-Hub/access-om3-experiments @ 880ef40) + one commit of run bookkeeping |
| branch `om3-25km-ryf-check` | 1-month run from that experiment's year-20 restart; must reproduce its output bit for bit |
| `main: experiment-generator/*.yaml` | sweep files for the [ACCESS Experiment Generator](https://github.com/ACCESS-NRI/access-experiment-generator): which branches to make and the one-line changes in each |
| `main: experiment-generator/pbs/` | `gen_and_run.pbs` (generate + `payu run`), `resume_branches.pbs` (restart chains) |
| `main: experiment-generator/scripts/` | `perturb_restart.py` (make a noise restart), `check_perturbation.py` (verify one), `tasman_ke_check.py` (spin-up criterion), `tasman_run_record.py` (run record from payu's own logs) |
| `main: experiment-generator/README-tasman.md` | the Tasman sequence end to end, and what actually happened |
| `main: experiment-generator/tasman/as-run/` | the exact sweep and PBS files used on Gadi (absolute paths), kept for the record |

## How a run is made (the chain to review)

1. **Config branch** at a fixed commit (this repo, or an upstream repo at a pinned sha named in the sweep file).
2. **Sweep file** (`experiment-generator/<name>.yaml`): the Experiment Generator clones the branch and makes one git
   branch per member, each differing only in the keys listed (`MOM_input: CORIOLIS_SCHEME`, `config.yaml: restart`,
   `experiment`). Diff two generated branches and only those keys should differ.
3. **payu** runs each branch (`payu run -n N`); payu records every job in `archive/<experiment>/payu_jobs/`, the
   restart it started from in `outputNNN/manifests/restart.yaml` (with md5), and the parameters actually used in
   `outputNNN/MOM_parameter_doc.*`.
4. **Analysis** in decoding-om3 reads the archive through `scripts/paths.py`, writes `data/`, draws figures.

## Noise members (the yardstick for chance)

`scripts/perturb_restart.py <restart dir> <new dir> <seed> [--ocean-only]` copies a restart directory and adds
N(0, 10⁻⁶ °C) to `Temp` at every ocean cell, nothing else. Seeds: ANU-TUB 17112026; Tasman 1 and 2; 25 km 1 and 2.
ACCESS-OM3 stores a checksum attribute with each restart field and stops if it does not match the data; the script
recomputes it exactly as MOM6 does (wrapping 64-bit sum of the float64 bit patterns; for restarts split into IO tiles,
the sum over all tiles, written to every tile). `--ocean-only` keeps land at exactly 0, needed when a mask table drops
all-land processor tiles. (MOM6's `RESTART_CHECKSUMS_REQUIRED = False` would also work, but it would make the noise
members' `MOM_input` differ from the control; all runs so far use the recomputed checksum, so keep it that way.)
`scripts/check_perturbation.py <original> <perturbed> [--json out]` must report: only `Temp` differs, every ocean
cell changed, no land cell changed, standard deviation 1.00e-6 °C. Its records sit next to each noise restart as
`perturbation_check.json`.

## Rules for changes

* **Commits must be signed** (they show as Verified on GitHub) and use the repository's configured identity. Never
  commit unsigned, never rewrite history in a way that drops signatures, never force-push.
* **Do not edit a config branch's history.** Configurations that have been run are fixed: add a new commit (and say
  in its message whether it changes answers) or a new branch. A portable or bookkeeping commit must not change the
  model's answers; say so in the message and check it if you can (e.g. `MOM_parameter_doc.all` unchanged).
* **One change per member.** A scheme member differs from its control in `CORIOLIS_SCHEME` only; a noise member in
  its restart only. Anything else that differs between members is a bug to report.
* **Never invent numbers.** Every number on the page comes from a script in decoding-om3 that reads the runs; if a
  number has no script, flag it.
* **Do not push to, or open pull requests on, organisation repositories** unless the maintainer asks. Do not touch
  Figshare.
* On Gadi: payu and the Experiment Generator need internet, so run them in `copyq` PBS jobs (or on a login node).

## Reviewing: good first checks

* `git diff <control branch> <member branch>` on generated branches: only the intended keys differ.
* For a run: compare `outputNNN/MOM_parameter_doc.all` between members (only `CORIOLIS_SCHEME` should differ), and
  `manifests/restart.yaml` against the restart the sweep file names.
* For a noise restart: run `check_perturbation.py` against its original.
* The 25 km control is the original experiment's own output for 1920–1924; it is valid only because
  `om3-25km-ryf-check` reproduces January 1920 bit for bit. Check that result before trusting any 25 km comparison.
* Open questions and known caveats are listed in the page's §6 cautions and in `README-tasman.md`.
