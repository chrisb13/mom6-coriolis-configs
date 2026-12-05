"""Print the toy's Coriolis acceleration at the page's worked u-point, next to the Gadi release run.

The worked point is CAu(I=4, j=4) (1-based) on the page "Coriolis in MOM6" (decoding-om3), section "Try it with
MOM6's own numbers". CAu also holds the kinetic-energy gradient, so the Coriolis part is CAu - gKEu.
  python3 codespaces/toy_check.py runs/toy-8x8-SADOURNY75_ENERGY [more run directories ...]
"""
import sys
from pathlib import Path
import numpy as np
import netCDF4

# CAu - gKEu at the worked point [m s-2], from the runs on the page (Gadi, access-om3/2026.05.004, Intel compiler)
GADI = {"SADOURNY75_ENERGY": 9.999963145516435e-06, "SADOURNY75_ENSTRO": 1.0208283350922035e-05,
        "ARAKAWA_HSU90": 1.0138843899370906e-05, "ARAKAWA_LAMB81": 1.0208286791910723e-05,
        "ARAKAWA_LAMB_BLEND": 1.0208286791910723e-05, "ROBUST_ENSTRO": 9.999945393103202e-06,
        "WENOVI3RD_PV_ENSTRO": 9.063590135445488e-06, "WENOVI5TH_PV_ENSTRO": 9.014941258550108e-06,
        "WENOVI7TH_PV_ENSTRO": 9.216192084252786e-06}
I, j = 4, 4


def coriolis_u(run):
    with netCDF4.Dataset(Path(run) / "toy.nc") as d:
        def g(n):  # last record, layer 1; drop the symmetric-memory index 0 (a periodic copy)
            a = np.array(d[n][-1, 0], dtype=float)
            return a[-8:, -8:]
        return g("CAu") - g("gKEu")


print(f"{'scheme':22s} {'this run':>12s} {'page (Gadi)':>12s}   in 10^-7 m s^-2, at u-point (I=4, j=4)")
for run in sys.argv[1:]:
    scheme = Path(run).name.split("toy-8x8-")[-1]
    c = coriolis_u(run)[j - 1, I - 1]
    ref = GADI.get(scheme)
    rel = "" if ref is None else f"   relative difference {abs(c - ref) / abs(ref):.1e}"
    print(f"{scheme:22s} {c / 1e-7:12.6f} {'' if ref is None else f'{ref / 1e-7:12.6f}'}{rel}")
print("f v alone would be 100: multiply-then-average (ENERGY) gives that here; average-then-multiply (ENSTRO) about 102.")
