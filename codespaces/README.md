# Run the simple Coriolis configurations in your browser

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/chrisb13/mom6-coriolis-configs/tree/codespaces?quickstart=1)

The page **Coriolis in MOM6** (Decoding ACCESS-OM3) runs MOM6 on NCI Gadi. The three simplest configurations need
no supercomputer, so they can also run in a GitHub Codespace: a Linux machine in the cloud with VS Code in your
browser. The container (`.devcontainer/`) builds MOM6's ocean-only executable `mom6-solo` with gfortran from the
same MOM6 commit as the Gadi release (ACCESS-NRI/MOM6 `d11a149`, FMS 2025.03).

You need a GitHub account. A Codespace uses your account's free monthly allowance. Stop or delete it when you
are done (github.com/codespaces).

## Try it

In the Codespace's terminal:

```bash
codespaces/run.sh toy-8x8 SADOURNY75_ENERGY     # multiply, then average
codespaces/run.sh toy-8x8 SADOURNY75_ENSTRO     # average, then multiply
python3 codespaces/toy_check.py runs/toy-8x8-*  # both, next to the page's numbers
```

The toy is an 8×8 ocean run for a single 1 s step. `toy_check.py` prints the Coriolis acceleration at the page's
worked u-point (`CAu − gKEu` at I = 4, j = 4), next to the value from the Gadi run on the page. Multiply-then-average
gives 100 (in 10⁻⁷ m s⁻²), which is just *f v*. Average-then-multiply gives about 102. The page's "Try it with MOM6's
own numbers" section explains where the 2 % comes from.

Any `CORIOLIS_SCHEME` works: `SADOURNY75_ENERGY`, `SADOURNY75_ENSTRO`, `ARAKAWA_HSU90`, `ARAKAWA_LAMB81`,
`ARAKAWA_LAMB_BLEND`, `ROBUST_ENSTRO`, `WENOVI3RD_PV_ENSTRO`, `WENOVI5TH_PV_ENSTRO`, `WENOVI7TH_PV_ENSTRO`.

Longer runs (each writes `runs/<name>/quicklook.png` of the last snapshot; open it from the file explorer):

```bash
codespaces/run.sh gyre SADOURNY75_ENSTRO 30    # wind-driven gyre, 25 km, 30 days (the page runs 180)
NP=2 codespaces/run.sh jet SADOURNY75_ENERGY 40  # two-layer jet, 10 km, 40 days (the page runs 400)
```

Times in this container on a GitHub runner (workflow run of 5 Dec 2026): building the container about 5 min, the
toy under 1 s, the gyre about 6.5 s per model day (10 days in 65 s). The jet was only timed on Gadi with an
unoptimised build (about 40 s per model day), so expect roughly 15 s per model day here.

## What if the Earth spun the other way? (film: "Why the spin matters")

The Decoding MOM6 film *Why the spin matters* runs MOM6's double gyre (branch `double-gyre`: 44 × 40 cells, two
layers, 30°N–50°N) three times, changing only the planet's spin `OMEGA`:

```bash
codespaces/spin.sh        # our spin, spinning backwards, almost no spin: 1 model year each, then runs/spin.png
codespaces/spin.sh 5      # 5 years each (the film ran 30)
OMEGA=-7.2921e-5 codespaces/run.sh double-gyre SADOURNY75_ENERGY 365   # one run, any spin you like
```

What to look for in `runs/spin.png`: with our spin the fast boundary current hugs the western side; spin the Earth
backwards and it moves to the eastern side; with almost no spin (1/1000 of ours; exactly zero breaks parts of the
model) there is no boundary current at all, and the gyres are about ten times stronger, held back only by friction.
Year 1 already shows it. On Gadi (4 cores) all three years took 1.6 min with the release's `mom6-solo`; expect a few
minutes on a 2-core Codespace.

## What happens

`run.sh` copies a configuration from its branch (`toy-8x8`, `gyre`, `jet`) into `runs/<name>-<scheme>/`. It makes
the toy's two input files with `input/make_inputs.py` and writes the scheme (and run length) into `MOM_override`.
Then it runs `mpirun mom6-solo`. Everything else is the branch's own `MOM_input`, the same file the page's runs used.
Read the Coriolis code itself at `$MOM6_SRC/src/core/MOM_CoriolisAdv.F90`.

The configurations on the other branches (Tasman Sea, global 25 km, ANU-TUB) need Gadi.

## Differences from Gadi

On Gadi the executable comes from the ACCESS-OM3 release, built with the Intel compiler and CMake. Here it is
built with gfortran and MOM6's autoconf build, without the ACCESS coupling or biogeochemistry (not used by these
configurations). Expect the same numbers to many digits, not bit for bit.

Tested (5 Dec 2026) with the same build script and gfortran 14 on Gadi:

* toy-8x8, all nine schemes: the Coriolis acceleration at the worked u-point is the same as the page's Gadi runs
  to every printed digit;
* gyre, ENSTRO, 30 days: energy in `ocean.stats` equals the page's run (`gyre-enstro`, KH = 67200) to all 17 digits;
* jet (10 km), ENERGY, 2 days: energy agrees with the page's run to 14 significant figures.

The container itself (Ubuntu 24.04, gfortran 13, `-O2`) was checked by the workflow below: the toy's ENERGY and
ENSTRO values are again identical to the page's.

The workflow `.github/workflows/codespace-toys.yml` builds this container on a GitHub runner and runs the toy and a
short gyre in it, whenever these files change.
