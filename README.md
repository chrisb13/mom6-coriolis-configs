# Double gyre: what if the Earth spun the other way?

MOM6's classic double gyre (MOM6-examples `ocean_only/double_gyre`): a closed basin from 30°N to 50°N, 44 × 40
cells, two layers, the analytic two-gyre wind, 30 years. No input files: grid, depth and wind are analytic.

The film **Why the spin matters** (Decoding MOM6, part 0) runs it three times. Only `OMEGA` changes:

| run | `OMEGA` (s⁻¹) | what happens (year 30) |
|---|---|---|
| control | 7.2921E-05 | the familiar picture: the boundary current hugs the **western** side (about 16 Sv north at 35°N) |
| revf | -7.2921E-05 | the Earth spins backwards: f and β change sign, and the boundary current moves to the **eastern** side (about 16 Sv, flowing south) |
| norot | 7.2921E-08 | almost no spin (1/1000): no Sverdrup balance, no boundary current; a symmetric gyre held only by friction, about 10 times stronger (195 Sv) |

The gyres keep the turning sense the wind gives them; what the spin decides is which side the fast return flow
takes. Sweep file on `main`: `experiment-generator/double_gyre_spin.yaml`. To run it in your browser instead of on
Gadi, see the `codespaces` branch (`codespaces/spin.sh`).

## Running it

On NCI Gadi with payu (`module use /g/data/vk83/modules && module load payu`): `payu run`. About 12 minutes and
1.6 SU for 30 years on 4 cores. Executable: `mom6-solo` from access-mom6 2026.11.000 (ACCESS-OM3 2026.11.000),
built for Sapphire Rapids, so the queue is `normalsr`.

`docs/` holds MOM_parameter_doc.* and available_diags from the archived control run.

## Provenance

The film's runs were made from the first commit of this branch (DAYMAX and OMEGA in `MOM_override`). The commit
after it moves DAYMAX into `MOM_input`, writes OMEGA and CORIOLIS_SCHEME there explicitly at their default values
(so the Experiment Generator and `codespaces/run.sh` can change them) and adds this README, `config.yaml` and
`docs/`. Model settings are unchanged.

Written with Claude Code for the Decoding MOM6 film "Why the spin matters".
