"""Check what perturb_restart.py changed: compare a perturbed restart directory with the one it was copied from
(written with Claude Code, 2026-12-02).

Usage: python check_perturbation.py <original restart dir> <perturbed restart dir> [--json OUT]
For every file: non-netCDF files must be byte-identical; for netCDF files, lists the variables whose values differ.
Expected result: only 'Temp' in the MOM6 restart differs; ocean points changed by noise of mean ~0 and standard
deviation 1e-6 degC; land points (Temp == 0) unchanged; Temp's checksum attribute rewritten.
--json writes the same facts to a file (e.g. <perturbed dir>/perturbation_check.json) as a record of the run.
"""
import argparse, json
from pathlib import Path
import numpy as np
import netCDF4 as nc

ap = argparse.ArgumentParser()
ap.add_argument("orig"); ap.add_argument("pert"); ap.add_argument("--json")
a = ap.parse_args()
A, P = Path(a.orig), Path(a.pert)
rec = {"original": str(A.resolve()), "perturbed": str(P.resolve()), "files": {}}
ok = True
for f in sorted(p for p in A.iterdir() if p.is_file()):
    g = P / f.name
    if not g.exists():
        rec["files"][f.name] = "MISSING in perturbed dir"; ok = False; continue
    if ".nc" not in f.name:
        same = f.read_bytes() == g.read_bytes()
        rec["files"][f.name] = "identical" if same else "DIFFERS"; ok &= same; continue
    with nc.Dataset(f) as x, nc.Dataset(g) as y:
        for d in (x, y):
            d.set_auto_maskandscale(False)        # raw stored values: fill values and NaNs compare as stored
        diff = [v for v in x.variables if np.asarray(x[v][:]).tobytes() != np.asarray(y[v][:]).tobytes()]
        r = {"variables that differ": diff}
        if diff and diff != ["Temp"]:
            ok = False
        if "Temp" in diff:
            t0 = np.asarray(x["Temp"][:], "f8"); d = np.asarray(y["Temp"][:], "f8") - t0
            ocean = t0 != 0
            r["Temp"] = {"ocean points": int(ocean.sum()), "ocean points changed": int(np.count_nonzero(d[ocean])),
                         "land points changed": int(np.count_nonzero(d[~ocean])),
                         "change mean (degC)": float(d[ocean].mean()), "change std (degC)": float(d[ocean].std()),
                         "change max abs (degC)": float(np.abs(d).max()),
                         "checksum": [x["Temp"].getncattr("checksum").strip() if "checksum" in x["Temp"].ncattrs() else None,
                                      y["Temp"].getncattr("checksum").strip() if "checksum" in y["Temp"].ncattrs() else None]}
        rec["files"][f.name] = r if diff else "identical values"
rec["as expected"] = ok
print(json.dumps(rec, indent=1))
if a.json:
    Path(a.json).write_text(json.dumps(rec, indent=1))
