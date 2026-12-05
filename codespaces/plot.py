"""Quick look at a gyre or jet run: last saved snapshot -> <run>/quicklook.png
  python3 codespaces/plot.py runs/gyre-SADOURNY75_ENSTRO
"""
import sys
from pathlib import Path
import numpy as np
import netCDF4
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

run = Path(sys.argv[1])
with netCDF4.Dataset(run / "snap.nc") as d:
    t = float(d["time"][-1])
    if "SSH" in d.variables:                               # gyre: sea-surface height and speed
        panels = [("SSH", np.array(d["SSH"][-1]), "sea-surface height [m]", "RdBu_r")]
    else:                                                  # jet: relative vorticity of the top layer
        rv = np.array(d["RV"][-1, 0])
        panels = [("RV", rv, "relative vorticity, top layer [s$^{-1}$]", "RdBu_r")]
fig, axs = plt.subplots(1, len(panels), figsize=(6 * len(panels), 5), squeeze=False)
for ax, (n, a, lab, cm) in zip(axs[0], panels):
    v = np.nanmax(np.abs(a))
    im = ax.imshow(a, origin="lower", cmap=cm, vmin=-v, vmax=v)
    fig.colorbar(im, ax=ax, label=lab)
    ax.set_title(f"{run.name}, day {t:.0f}")
fig.savefig(run / "quicklook.png", dpi=110, bbox_inches="tight")
print("wrote", run / "quicklook.png")
