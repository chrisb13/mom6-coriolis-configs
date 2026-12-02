"""Spin-up check for the Tasman RYF controls (written with Claude Code, 2026-11-24; portable version 2026-12-02).

A resolution counts as spun up when its annual-mean domain KE (MOM6 ocean.stats "En") changes by less than THRESH for
two consecutive years. Chris's criterion: 5% (relaxed from 2% on 2026-11-25). With 5%, all three controls first pass
at the end of 1905, and again over 1908-1909; the Coriolis branches start from the end of the 10-year spin-up (1909).

Usage: python tasman_ke_check.py <payu archive dir> [--thresh 0.05] [--plot out.png]
  e.g. python tasman_ke_check.py /scratch/$PROJECT/$USER/access-om3/archive
Reads <archive>/tasman_ryf_{4th,10th,20th}/output*/ocean.stats (the controls' experiment names).
"""
import argparse, glob
from pathlib import Path
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("archive")
ap.add_argument("--thresh", type=float, default=0.05)
ap.add_argument("--plot")
a = ap.parse_args()
DAY0 = 693135          # 1900-01-01 in the model's day count (NO_LEAP)


def read(f):
    d, en = [], []
    for l in open(f).read().splitlines():
        p = l.split(",")
        if len(p) > 3 and p[3].split()[:1] == ["En"]:     # data lines only (these ocean.stats files have no header)
            d.append(float(p[1])); en.append(float(p[3].split()[1]))
    return np.array(d), np.array(en)


out = {}
for r in ["ryf_4th", "ryf_10th", "ryf_20th"]:
    files = sorted(glob.glob(str(Path(a.archive) / f"tasman_{r}/output*/ocean.stats")))
    if not files:
        print(f"{r}: no output"); continue
    parts = [read(f) for f in files]
    d = np.concatenate([p[0] for p in parts]); en = np.concatenate([p[1] for p in parts])
    d, i = np.unique(d, return_index=True); en = en[i]     # each segment's first line repeats the previous segment's last
    yr = np.floor((d - DAY0 - 1e-6) / 365).astype(int)    # a stamp at the end of day k belongs to the year containing day k
    years = sorted(set(yr))
    full = [y for y in years if (yr == y).sum() >= 360]
    means = {y: en[yr == y].mean() for y in years}
    rel = {y: means[y] / means[y - 1] - 1 for y in full if y - 1 in full}
    ok = [y for y in rel if abs(rel[y]) < a.thresh and (y - 1) in rel and abs(rel[y - 1]) < a.thresh]
    out[r] = (d, en)
    print(f"{r:9s} annual-mean En (1e-3 m2/s2, * = partial): "
          + "  ".join(f"{1900+y}:{means[y]*1e3:.3f}{'' if y in full else '*'}" for y in years))
    print(f"{'':9s} change vs previous full year: " + "  ".join(f"{1900+y}:{rel[y]*100:+.1f}%" for y in rel))
    print(f"{'':9s} 2 consecutive years < {a.thresh*100:.0f}% at the end of: "
          + (", ".join(str(1900 + y) for y in ok) if ok else "none yet"))

if a.plot and out:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4))
    for r, (d, en) in out.items():
        ax.plot(1900 + (d - DAY0) / 365, en * 1e3, label=r.replace("ryf_", "1/").replace("th", ""))
    ax.set_xlabel("model year"); ax.set_ylabel("domain-mean KE (1e-3 m2/s2)"); ax.legend()
    ax.set_title("Tasman RYF controls: spin-up")
    fig.savefig(a.plot, dpi=80, bbox_inches="tight"); print("wrote", a.plot)
