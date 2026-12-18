"""Compare double-gyre runs that differ only in the planet's spin (OMEGA): streamfunction of the last model year
and the northward flow across the basin at 35N.  -> runs/spin.png
  python3 codespaces/plot_spin.py [RUN_DIR ...]     (default: every runs/double-gyre-* that has output)
Called by codespaces/run.sh after a double-gyre run, and by codespaces/spin.sh.
"""
import sys
import re
from pathlib import Path
import numpy as np
import netCDF4
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent.parent / "runs"
args = [Path(a) for a in sys.argv[1:]]
runs = sorted(here.glob("double-gyre-*")) if len(args) <= 1 else args   # one run given (from run.sh): show all


def omega(run):
    doc = run / "MOM_parameter_doc.all"
    if doc.exists():
        m = re.search(r"^OMEGA = (\S+)", doc.read_text(), re.M)
        if m:
            return float(m.group(1))
    return 7.2921e-5


def name(om):
    if om < 0:
        return "spinning backwards"
    return "our spin" if om > 1e-6 else "almost no spin (1/1000)"


def last_year(run):
    files = sorted(run.glob("cont_*.nc"))
    if not files:
        return None
    uh, vh, t = [], [], []
    for f in files:
        with netCDF4.Dataset(f) as d:
            uh.append(np.ma.filled(d["uh"][:], 0.0).sum(1)); vh.append(np.ma.filled(d["vh"][:], 0.0).sum(1)); t.append(np.array(d["Time"][:]))
            xq, yh, xh, yq = (np.array(d[k][:]) for k in ("xq", "yh", "xh", "yq"))
    uh, vh, t = np.concatenate(uh), np.concatenate(vh), np.concatenate(t)
    k = t > t[-1] - 365
    return dict(uh=uh[k].mean(0), vh=vh[k].mean(0), xq=xq, yh=yh, xh=xh, yq=yq, years=t[-1] / 365)


data = [(omega(r), r, last_year(r)) for r in runs]
data = sorted([x for x in data if x[2] is not None], key=lambda x: -x[0] if x[0] > 1e-6 else (1 if x[0] < 0 else 2))
if not data:
    sys.exit("no double-gyre output yet: run codespaces/spin.sh")
n = len(data)
fig = plt.figure(figsize=(4.4 * n, 8), constrained_layout=True)
gs = fig.add_gridspec(2, n, height_ratios=[1.3, 1])
sec = fig.add_subplot(gs[1, :])
for i, (om, run, d) in enumerate(data):
    psi = -np.cumsum(d["uh"], axis=0) / 1e6          # Sv; integrated from the southern wall
    lim = max(float(np.nanmax(np.abs(psi))), 1e-3)
    ax = fig.add_subplot(gs[0, i])
    im = ax.pcolormesh(d["xq"], d["yh"], psi, cmap="RdBu_r", vmin=-lim, vmax=lim, shading="auto")
    ax.contour(d["xq"], d["yh"], psi, levels=np.linspace(-lim, lim, 13), colors="k", linewidths=0.5)
    ax.axhline(35, color="0.3", lw=0.8, ls="--")
    ax.set_title(f"{name(om)}\nOMEGA = {om:.4g} s$^{{-1}}$, year {d['years']:.0f}, max {lim:.0f} Sv", fontsize=10)
    fig.colorbar(im, ax=ax, shrink=0.8, label="streamfunction (Sv)")
    j = int(np.argmin(np.abs(d["yq"] - 35)))
    v = d["vh"][j] / 1e6
    s = 0.1 if 0 < om < 1e-6 else 1
    sec.plot(d["xh"], v * s, lw=2, label=name(om) + (" (÷10)" if s != 1 else ""))
    k = max(1, len(v) // 5)
    print(f"{name(om):26s} 35N northward Sv: west fifth {v[:k].sum():+6.1f}  middle {v[k:-k].sum():+6.1f}  "
          f"east fifth {v[-k:].sum():+6.1f}")
sec.axhline(0, color="0.5", lw=0.6); sec.grid(alpha=0.3); sec.legend(fontsize=9)
sec.set_xlabel("longitude (degrees)"); sec.set_ylabel("northward transport per column (Sv)")
sec.set_title("Northward flow at 35N, last year: the narrow spike is the boundary current. Which side is it on?")
fig.suptitle("MOM6 double gyre: same wind, different spin", fontsize=12)
out = here / "spin.png"
fig.savefig(out, dpi=110)
print("wrote", out)
