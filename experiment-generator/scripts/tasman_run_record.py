"""Write the run record of the Tasman RYF runs (written with Claude Code, 2026-12-02).

For every payu experiment in the archive it lists: the config (control directory, branch, commit, uncommitted
changes), the restart it started from (path and md5 of each restart file, from payu's restart manifest), the
CORIOLIS_SCHEME used, and every payu job (counter, job ID, model dates, exit status, run time), plus any error logs
kept from failed attempts. Everything is read from payu's own records (archive/<expt>/payu_jobs/*/run/*.json,
outputNNN/manifests/restart.yaml, outputNNN/MOM_input); nothing is typed in by hand.

Usage: python tasman_run_record.py <payu archive dir> [--out RUN_RECORD.md] [--expts ...] [--moved OLD=NEW ...]
  --moved: control directories that moved after the runs (payu recorded the old path)
Default: every tasman_ryf_* experiment in the archive.
"""
import argparse, glob, json, re, subprocess
from datetime import datetime
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("archive")
ap.add_argument("--out", default="RUN_RECORD.md")
ap.add_argument("--expts", nargs="*")
ap.add_argument("--moved", nargs="*", default=[])
a = ap.parse_args()
A = Path(a.archive)
expts = a.expts or sorted(p.name for p in A.glob("tasman_ryf_*") if p.is_dir())


def git(path, *args):
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    return r.stdout.rstrip() if r.returncode == 0 else ""


def jobs(e):
    out = []
    for f in glob.glob(str(A / e / "payu_jobs/*/run/*.json")):
        d = json.load(open(f))
        t = d.get("timings", {})
        out.append(dict(counter=d.get("payu_current_run"), job=d.get("scheduler_job_id", "").split(".")[0],
                        stage=d.get("stage"), status=d.get("payu_run_status", d.get("payu_model_run_status")),
                        start=d.get("model_start_time", ""), finish=d.get("model_finish_time", ""),
                        hours=(t.get("payu_model_run_duration_seconds") or 0) / 3600,
                        when=t.get("payu_start_time", "")[:16], control=d.get("payu_control_path", ""),
                        ncpus=d.get("payu_config", {}).get("ncpus")))
    return sorted(out, key=lambda j: (j["counter"] if j["counter"] is not None else -1, j["when"]))


lines = [f"# Tasman RYF run record", "",
         f"Generated {datetime.now():%Y-%m-%d %H:%M} by `scripts/tasman_run_record.py` from payu's records in `{A}`.", ""]
for e in expts:
    js = jobs(e)
    outs = sorted((A / e).glob("output[0-9]*"))
    lines += [f"## {e}", ""]
    ctrl = next((j["control"] for j in reversed(js) if j["control"]), "")
    for m in a.moved:
        old, new = m.split("=", 1)
        if ctrl.startswith(old) and not Path(ctrl).exists():
            ctrl = new + ctrl[len(old):]
    if ctrl and Path(ctrl).exists():
        dirty = [l[3:] for l in git(ctrl, "status", "--porcelain", "--untracked-files=no").splitlines()]
        payu_only = all(f.startswith(("manifests/", "docs/")) or f in ("access-om3.err", "access-om3.out", "env.yaml")
                        for f in dirty)
        lines.append(f"* config: `{ctrl}`, branch `{git(ctrl, 'branch', '--show-current')}`, HEAD "
                     f"`{git(ctrl, 'rev-parse', '--short', 'HEAD')}`; "
                     + ("no uncommitted changes" if not dirty else
                        "uncommitted: only files payu rewrites during a run (manifests/docs; runlog is off)" if payu_only else
                        "**uncommitted config changes:** " + ", ".join(dirty)))
        first = min((j["when"] for j in js if j["when"]), default="9999")
        log = [l.split("|", 2) for l in
               git(ctrl, "log", "--format=%h|%cd|%s", "--date=format:%Y-%m-%dT%H:%M", "-40").splitlines()]
        keep = [c for c in log if c[1] > first]
        keep += [c for c in log if c[1] <= first][:1]      # the commit in place when the first job started
        lines.append("* config commits since the first job (newest first; the last one listed is the commit in place "
                     "when the first job started; every output also archives config.yaml, MOM_input, nuopc.runconfig, manifests):")
        lines += [f"  * `{h}` {d} {m[:80]}" for h, d, m in keep]
    if outs:
        mi = (outs[0] / "MOM_input")
        if mi.exists():
            m = re.search(r'^CORIOLIS_SCHEME = (\S+)', mi.read_text(), re.M)
            lines.append(f"* CORIOLIS_SCHEME (output000 MOM_input): {m.group(1) if m else 'default'}")
        man = outs[0] / "manifests/restart.yaml"
        if man.exists():
            txt = man.read_text()
            ent = re.findall(r"^work/(\S+):\n  fullpath: (\S+)\n  hashes:\n(?:    binhash: \S+\n)?    md5: (\S+)", txt, re.M)
            if ent:
                lines.append(f"* started from restart `{Path(ent[0][1]).parent}`:")
                lines += [f"  * `{n}` md5 `{md5}`" for n, _, md5 in ent if ".mom6.r." in n]
            else:
                lines.append("* started from the initial condition (no prior restart)")
    lines.append(f"* archived outputs: {len(outs)}" + (f" (`{outs[0].name}` … `{outs[-1].name}`)" if outs else ""))
    have = {j["counter"] for j in js}
    nojob = [o.name for o in outs if int(o.name[6:]) not in have]
    if nojob:
        lines.append(f"* outputs without a payu job record (earlier payu job files not kept): {', '.join(nojob)}")
    errs = sorted((A / e / "error_logs").glob("*")) if (A / e / "error_logs").exists() else []
    if errs:
        lines.append("* error logs kept from failed attempts: " + ", ".join(f"`{p.name}`" for p in errs))
    if js:
        lines += ["", "| run | job | started | model period | status | model run (h) | cpus |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {j['counter']} | {j['job']} | {j['when']} | {j['start'][:10]} → {j['finish'][:10]} | "
                  f"{j['stage']} / {j['status']} | {j['hours']:.2f} | {j['ncpus']} |" for j in js]
    lines.append("")
Path(a.out).write_text("\n".join(lines))
print("wrote", a.out, "for", len(expts), "experiments")
