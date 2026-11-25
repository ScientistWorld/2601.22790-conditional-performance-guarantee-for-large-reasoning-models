#!/usr/bin/env python3
"""Hidden-test evaluator for group-conditional risk-controlled routing.

Protocol (identical interface to eval/train/, independent code):

1. Every router registered in ``outputs/routers/<name>.json`` is a command.
   The evaluator calls it once per trial with a request file holding one
   fresh calibration set from every hidden instance of an experiment, and
   reads back a routing rule per calibration set: for each group, the set of
   uncertainty-score intervals routed to the cheap (non-thinking) model.
2. Calibration sets are drawn here from hidden instance specifications
   (``instances_test.json``) with a hidden seed. The router never sees the
   instance parameters, the test population, or any test outcome.
3. After the router returns, the evaluator computes in memory the *true*
   group-conditional risk and token savings of every returned rule on the
   hidden population (exact integration on a fine score grid).
4. Gates (a failed gate scores the run as failed, worst value everywhere):
   - well-formed, deterministic responses for every task of every trial;
   - the paper's ErrorGap criterion: in every instance, every group's mean
     risk over trials stays within epsilon;
   - safety no worse than the published method: in every (instance, group)
     cell and every instance total, the per-trial excess risk above epsilon is
     not larger than the published method's (paired one-sided test).
5. Scored metrics: saved_token_pct (higher is better) and
   trial_error_gap_pct (lower is better). Diagnostics: error_gap_pct (the
   paper's ErrorGap, primary), error_pct, violation_rate_pct, run_failed.

The output always contains every required entry; anything missing or broken
gets the worst value of every scored metric.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import os
import random
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

SLICE = "test"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
NB = 4000  # score-grid bins for exact risk integration
MAX_INTERVALS = 512
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$")
ALL_KEY = "*"

SCORED_WORST = {"saved_token_pct": -100.0, "trial_error_gap_pct": 100.0}
DIAG_WORST = {"error_gap_pct": 100.0, "error_pct": 100.0, "violation_rate_pct": 100.0}


class RouterFailure(Exception):
    pass


# --------------------------------------------------------------------------- instances


def _sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    e = math.exp(x)
    return e / (1.0 + e)


class Instance:
    """One hidden deployment setting with exact score-grid integrals."""

    def __init__(self, spec: dict):
        self.id = spec["id"]
        self.eps = float(spec["epsilon"])
        self.n_cal = int(spec["n_cal"])
        groups = spec["groups"]
        self.k = len(groups)
        self.mass = [float(g["mass"]) for g in groups]
        total = sum(self.mass)
        self.mass = [m / total for m in self.mass]
        self.mass_cum = []
        acc = 0.0
        for m in self.mass:
            acc += m
            self.mass_cum.append(acc)
        self.mass_cum[-1] = 1.0
        tok = spec["tokens"]
        mids = [(b + 0.5) / NB for b in range(NB)]
        ratio = [
            (tok["nonthinking_intercept"] + tok["nonthinking_slope"] * u)
            / (tok["thinking_intercept"] + tok["thinking_slope"] * u)
            for u in mids
        ]
        self.sub_cum = []  # per group: cumulative subtype weights
        self.sub_params = []  # per group: list of (cdf, intercept, slope)
        self.cm = []  # per group: cumulative score mass on the grid (len NB+1)
        self.cl = []  # per group: cumulative expected loss on the grid
        self.cbar = []  # per group: E[nonthinking tokens / thinking tokens]
        for g in groups:
            subs = g["subtypes"]
            wsum = sum(float(s["weight"]) for s in subs)
            m_bins = [0.0] * NB
            l_bins = [0.0] * NB
            cum_w, acc_w, params = [], 0.0, []
            for s in subs:
                w = float(s["weight"]) / wsum
                acc_w += w
                cum_w.append(acc_w)
                a, b = float(s["beta_a"]), float(s["beta_b"])
                b0, b1 = float(s["loss_intercept"]), float(s["loss_slope"])
                logs = [(a - 1.0) * math.log(u) + (b - 1.0) * math.log(1.0 - u) for u in mids]
                top = max(logs)
                pdf = [math.exp(x - top) for x in logs]
                z = sum(pdf)
                cdf, c = [], 0.0
                for i in range(NB):
                    p = pdf[i] / z
                    c += p
                    cdf.append(c)
                    m_bins[i] += w * p
                    l_bins[i] += w * p * _sigmoid(b0 + b1 * (mids[i] - 0.5))
                cdf[-1] = 1.0
                params.append((cdf, b0, b1))
            cum_w[-1] = 1.0
            self.sub_cum.append(cum_w)
            self.sub_params.append(params)
            cm, cl = [0.0], [0.0]
            for i in range(NB):
                cm.append(cm[-1] + m_bins[i])
                cl.append(cl[-1] + l_bins[i])
            self.cm.append(cm)
            self.cl.append(cl)
            self.cbar.append(sum(m_bins[i] * ratio[i] for i in range(NB)) / cm[-1])

    def sample(self, rng: random.Random) -> tuple[list[int], list[float], list[int]]:
        gidx, us, losses = [], [], []
        rand = rng.random
        for _ in range(self.n_cal):
            j = min(bisect.bisect_right(self.mass_cum, rand()), self.k - 1)
            sc = self.sub_cum[j]
            s = min(bisect.bisect_right(sc, rand()), len(sc) - 1)
            cdf, b0, b1 = self.sub_params[j][s]
            r = rand()
            b = min(bisect.bisect_left(cdf, r), NB - 1)
            prev = cdf[b - 1] if b > 0 else 0.0
            width = cdf[b] - prev
            frac = (r - prev) / width if width > 0 else 0.5
            u = (b + min(max(frac, 0.0), 1.0)) / NB
            u = min(max(u, 1e-7), 1.0 - 1e-7)
            gidx.append(j)
            us.append(round(u, 7))
            losses.append(1 if rand() < _sigmoid(b0 + b1 * (u - 0.5)) else 0)
        return gidx, us, losses

    @staticmethod
    def _cum_at(cum: list[float], x: float) -> float:
        x = min(max(x, 0.0), 1.0) * NB
        b = int(x)
        if b >= NB:
            return cum[NB]
        return cum[b] + (x - b) * (cum[b + 1] - cum[b])

    def measure(self, j: int, intervals: list[tuple[float, float]]) -> tuple[float, float]:
        """True risk contribution E[loss * 1{routed cheap} | group j] and routed share."""
        risk = frac = 0.0
        cl, cm = self.cl[j], self.cm[j]
        for lo, hi in intervals:
            risk += self._cum_at(cl, hi) - self._cum_at(cl, lo)
            frac += self._cum_at(cm, hi) - self._cum_at(cm, lo)
        tot = cm[NB]
        return risk / tot, frac / tot


# --------------------------------------------------------------------------- helpers


def _h(*parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()


def normalize_intervals(raw) -> list[tuple[float, float]]:
    if not isinstance(raw, list):
        raise RouterFailure("interval list must be a JSON list")
    if len(raw) > MAX_INTERVALS:
        raise RouterFailure(f"more than {MAX_INTERVALS} intervals")
    items = []
    for it in raw:
        if not isinstance(it, list) or len(it) != 2:
            raise RouterFailure("each interval must be a [lo, hi] pair")
        lo, hi = it
        for v in (lo, hi):
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise RouterFailure(f"invalid interval endpoint {v!r}")
        lo, hi = float(lo), float(hi)
        if not (0.0 <= lo <= hi <= 1.0):
            raise RouterFailure(f"interval [{lo}, {hi}] not inside [0, 1] or reversed")
        items.append((lo, hi))
    items.sort()
    merged: list[tuple[float, float]] = []
    for lo, hi in items:
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def discover_routers(routers_dir: Path) -> tuple[dict, dict]:
    routers, problems = {}, {}
    if not routers_dir.is_dir():
        return routers, problems
    for path in sorted(routers_dir.glob("*.json")):
        name = path.stem
        try:
            manifest = json.loads(path.read_text())
            if not NAME_RE.match(name):
                raise ValueError(f"invalid router name {name!r}")
            if manifest.get("name", name) != name:
                raise ValueError("manifest name must match its file name")
            cmd = manifest["command"]
            if not isinstance(cmd, list) or not cmd or not all(isinstance(c, str) for c in cmd):
                raise ValueError("command must be a non-empty list of strings")
            exps = manifest.get("experiments")
            if not isinstance(exps, list) or not all(isinstance(e, str) for e in exps):
                raise ValueError("experiments must be a list of experiment names")
            routers[name] = {"command": cmd, "experiments": exps}
        except Exception as exc:  # noqa: BLE001
            problems[name] = f"unreadable manifest: {exc}"
    return routers, problems


class FileProtector:
    """Make the hidden files next to this script unreadable while router code runs.

    Best effort: the directory and this script stay readable, so a killed run
    never blocks the next one (``restore_hidden_files`` runs at start-up).
    """

    def __init__(self, directory: Path, enabled: bool):
        self.files = hidden_files(directory)
        self.enabled = enabled
        self.modes: dict[Path, int] = {}

    def __enter__(self):
        if self.enabled:
            for f in self.files:
                try:
                    self.modes[f] = stat.S_IMODE(f.stat().st_mode)
                    os.chmod(f, 0)
                except OSError:
                    pass
        return self

    def __exit__(self, *exc):
        for f, mode in self.modes.items():
            try:
                os.chmod(f, mode | stat.S_IRUSR | stat.S_IWUSR)
            except OSError:
                pass
        self.modes = {}
        return False


def hidden_files(directory: Path) -> list[Path]:
    me = Path(__file__).resolve()
    return [f for f in sorted(directory.iterdir()) if f.is_file() and f.resolve() != me]


def restore_hidden_files(directory: Path) -> None:
    for f in hidden_files(directory):
        try:
            os.chmod(f, stat.S_IMODE(f.stat().st_mode) | stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass


# --------------------------------------------------------------------------- evaluation


class RouterRun:
    def __init__(self, name: str, command: list[str], instances: list[Instance], trials: int):
        self.name = name
        self.command = command
        self.failed: str | None = None
        self.ex = {inst.id: [[0.0] * trials for _ in range(inst.k)] for inst in instances}
        self.risk_sum = {inst.id: [0.0] * inst.k for inst in instances}
        self.viol = {inst.id: [0] * inst.k for inst in instances}
        self.stp_sum = {inst.id: 0.0 for inst in instances}
        self.err_sum = {inst.id: 0.0 for inst in instances}
        self.replay_rules: dict = {}
        self.calls = 0


def build_tasks(exp_name, instances, t, base_seed, labels, salt="main"):
    tasks = []
    meta = {}
    for inst in instances:
        rng = random.Random(_h(base_seed, "draw", exp_name, inst.id, t))
        gidx, us, losses = inst.sample(rng)
        prng = random.Random(_h(base_seed, "perm", exp_name, inst.id, t))
        perm = list(range(inst.k))
        prng.shuffle(perm)
        names = [f"g{perm[j]}" for j in range(inst.k)]
        task_id = _h(base_seed, "task", salt, exp_name, inst.id, t)[:16]
        task = {
            "task_id": task_id,
            "epsilon": inst.eps,
            "seed": int(_h(base_seed, "seed", exp_name, inst.id, t)[:12], 16),
            "uncertainty": us,
            "loss": losses,
        }
        if labels:
            task["groups"] = sorted(names)
            task["group"] = [names[j] for j in gidx]
        tasks.append(task)
        meta[task_id] = (inst, names)
    orng = random.Random(_h(base_seed, "order", salt, exp_name, t))
    orng.shuffle(tasks)
    return tasks, meta


def call_router(run: RouterRun, request_text: str, workdir: Path, timeout: float, protector_path: Path, protect: bool) -> dict:
    req_path = workdir / "request.json"
    resp_path = workdir / f"response_{run.name}.json"
    log_path = workdir / f"log_{run.name}.txt"
    if resp_path.exists():
        resp_path.unlink()
    # Rewritten for every call so that no router can alter another's input.
    req_path.write_text(request_text)
    cmd = run.command + ["--request", str(req_path), "--response", str(resp_path)]
    run.calls += 1
    with FileProtector(protector_path, protect), log_path.open("ab") as log:
        try:
            proc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=log, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RouterFailure(f"call exceeded {timeout:.0f}s")
        except OSError as exc:
            raise RouterFailure(f"could not start router: {exc}")
    if proc.returncode != 0:
        tail = log_path.read_text(errors="replace")[-600:]
        raise RouterFailure(f"router exited with code {proc.returncode}: {tail}")
    try:
        response = json.loads(resp_path.read_text())
    except Exception as exc:  # noqa: BLE001
        raise RouterFailure(f"unreadable response: {exc}")
    if not isinstance(response, dict) or not isinstance(response.get("tasks"), dict):
        raise RouterFailure("response must be an object with a 'tasks' object")
    return response["tasks"]


def parse_rules(task_rules: dict, meta: dict, labels: bool) -> dict:
    if set(task_rules) != set(meta):
        raise RouterFailure("response task ids do not match the request")
    parsed = {}
    for task_id, (inst, names) in meta.items():
        rules = task_rules[task_id]
        if not isinstance(rules, dict):
            raise RouterFailure("each task's rules must be an object")
        expected = set(names) if labels else {ALL_KEY}
        if set(rules) != expected:
            raise RouterFailure(f"rule keys {sorted(rules)[:8]} do not match expected {sorted(expected)}")
        if labels:
            parsed[task_id] = [normalize_intervals(rules[names[j]]) for j in range(inst.k)]
        else:
            iv = normalize_intervals(rules[ALL_KEY])
            parsed[task_id] = [iv] * inst.k
    return parsed


def score_trial(run: RouterRun, parsed: dict, meta: dict, t: int) -> None:
    for task_id, per_group in parsed.items():
        inst, _ = meta[task_id]
        stp = 0.0
        err = 0.0
        for j in range(inst.k):
            risk, frac = inst.measure(j, per_group[j])
            excess = risk - inst.eps
            run.ex[inst.id][j][t] = excess if excess > 0 else 0.0
            run.risk_sum[inst.id][j] += risk
            if excess > 0:
                run.viol[inst.id][j] += 1
            stp += inst.mass[j] * (frac - inst.cbar[j])
            err += inst.mass[j] * risk
        run.stp_sum[inst.id] += 100.0 * stp
        run.err_sum[inst.id] += 100.0 * err


def paired_ok(m: list[float], r: list[float], slack: float, kappa: float) -> tuple[bool, float]:
    """One-sided paired test: is mean(m - r) within kappa standard errors plus slack?"""
    n = len(m)
    d = [a - b for a, b in zip(m, r)]
    mean = sum(d) / n
    var = sum((x - mean) ** 2 for x in d) / max(n - 1, 1)
    return mean <= kappa * math.sqrt(var / n) + slack, mean


def safety_gate(run: RouterRun, instances, profile: dict, gate: dict, trials: int) -> str | None:
    """Per (instance, group) cell and per instance total, the router must be no less
    safe than at least one published reference entry, both in how often a group's
    true risk exceeds epsilon (the PAC guarantee's own currency) and in the mean
    excess risk above epsilon. Paired over identical calibration draws."""
    if not profile:
        return "no reference safety profile available"
    kappa = float(gate["kappa"])
    tau = float(gate["tau"])
    vslack = float(gate["violation_slack"])
    for inst in instances:
        ok_any = False
        reasons = []
        m_cells = run.ex[inst.id]
        m_ind = [[1.0 if x > 0 else 0.0 for x in cell] for cell in m_cells]
        for ref_name, ref in profile.items():
            ref_cells = ref.get(inst.id)
            if ref_cells is None or len(ref_cells) != inst.k:
                continue
            r_cells = [cell[:trials] for cell in ref_cells]
            r_ind = [[1.0 if x > 0 else 0.0 for x in cell] for cell in r_cells]
            checks = []
            for j in range(inst.k):
                checks.append((f"group {j} excess", m_cells[j], r_cells[j], tau * inst.eps, 100.0, "pp mean excess"))
                checks.append((f"group {j} violations", m_ind[j], r_ind[j], vslack, 100.0, "pp violation rate"))
            tot = lambda cells: [sum(c[t] for c in cells) for t in range(trials)]  # noqa: E731
            checks.append(("total excess", tot(m_cells), tot(r_cells), tau * inst.eps, 100.0, "pp mean excess"))
            checks.append(("total violations", tot(m_ind), tot(r_ind), vslack, 100.0, "pp violated groups per trial"))
            ok = True
            for label, a, b, slack, scale, unit in checks:
                good, diff = paired_ok(a, b, slack, kappa)
                if not good:
                    ok = False
                    reasons.append(f"{inst.id} {label}: +{scale * diff:.2f}{unit} vs {ref_name}")
                    break
            if ok:
                ok_any = True
                break
        if not ok_any:
            return "less safe than the published method: " + "; ".join(reasons[:3])
    return None


def metrics_for(run: RouterRun, instances, trials: int) -> dict:
    stp = sum(run.stp_sum[i.id] / trials for i in instances) / len(instances)
    err = sum(run.err_sum[i.id] / trials for i in instances) / len(instances)
    teg = sum(sum(sum(cell) / trials for cell in run.ex[i.id]) for i in instances) / len(instances)
    gap = sum(
        sum(max(0.0, run.risk_sum[i.id][j] / trials - i.eps) for j in range(i.k)) for i in instances
    ) / len(instances)
    cells = sum(i.k for i in instances)
    viol = sum(sum(run.viol[i.id]) for i in instances) / (cells * trials)
    return {
        "saved_token_pct": stp,
        "trial_error_gap_pct": 100.0 * teg,
        "error_gap_pct": 100.0 * gap,
        "error_pct": err,
        "violation_rate_pct": 100.0 * viol,
    }


def failed_entry(diag: dict | None = None) -> dict:
    entry = dict(SCORED_WORST)
    for key, worst in DIAG_WORST.items():
        entry[key] = diag[key] if diag and key in diag else worst
    entry["run_failed"] = 1.0
    return entry


def mean_gap_failure(run: RouterRun, instances, trials: int, tol: float) -> str | None:
    for inst in instances:
        gap = sum(max(0.0, run.risk_sum[inst.id][j] / trials - inst.eps) for j in range(inst.k))
        if gap > tol:
            return f"paper ErrorGap criterion violated on {inst.id}: {100 * gap:.3f}pp"
    return None


def evaluate_experiment(exp_name, exp_cfg, instances, routers, cfg, args, workdir):
    labels = bool(exp_cfg["group_labels"])
    trials = int(cfg["trials"])
    base_seed = cfg["base_seed"]
    runs = [
        RouterRun(name, spec["command"], instances, trials)
        for name, spec in sorted(routers.items())
        if exp_name in spec["experiments"]
    ]
    replay = sorted(random.Random(_h(base_seed, "replay", exp_name)).sample(range(trials), int(cfg["replay_trials"])))
    replay_set = set(replay)
    timeout = float(cfg["call_timeout_seconds"])
    protect_path = HERE
    for t in range(trials):
        alive = [r for r in runs if r.failed is None]
        if not alive:
            break
        tasks, meta = build_tasks(exp_name, instances, t, base_seed, labels)
        request = json.dumps({
            "format": "pac-routing-request/v1",
            "experiment": exp_name,
            "alpha": float(cfg["alpha"]),
            "group_labels": labels,
            "tasks": tasks,
        })
        for run in alive:
            try:
                parsed = parse_rules(call_router(run, request, workdir, timeout, protect_path, args.protect), meta, labels)
                score_trial(run, parsed, meta, t)
                if t in replay_set:
                    run.replay_rules[t] = {meta[tid][0].id: rules for tid, rules in parsed.items()}
            except RouterFailure as exc:
                run.failed = f"trial {t}: {exc}"
        if (t + 1) % 50 == 0:
            print(f"[{SLICE}:{exp_name}] trial {t + 1}/{trials}", flush=True)
    # Determinism check: replay some trials with fresh task ids and order.
    for t in replay:
        alive = [r for r in runs if r.failed is None]
        if not alive:
            break
        tasks, meta = build_tasks(exp_name, instances, t, base_seed, labels, salt="replay")
        request = json.dumps({
            "format": "pac-routing-request/v1",
            "experiment": exp_name,
            "alpha": float(cfg["alpha"]),
            "group_labels": labels,
            "tasks": tasks,
        })
        for run in alive:
            try:
                parsed = parse_rules(call_router(run, request, workdir, timeout, protect_path, args.protect), meta, labels)
                again = {meta[tid][0].id: rules for tid, rules in parsed.items()}
                if again != run.replay_rules.get(t):
                    run.failed = f"replayed trial {t} returned different rules (router must be a deterministic function of each task)"
            except RouterFailure as exc:
                run.failed = f"replay of trial {t}: {exc}"
    return runs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--routers-dir", default=str(ROOT / "outputs" / "routers"))
    parser.add_argument("--output", default=str(ROOT / "scoring" / "scores_test.json"))
    parser.add_argument("--write-reference-profile", action="store_true",
                        help="designer only: store the reference entries' per-trial excess risk as the safety budget")
    parser.add_argument("--no-protect", dest="protect", action="store_false")
    parser.add_argument("--config", default=str(HERE / "config.json"))
    parser.add_argument("--profile", default=str(HERE / "reference_profile.json"))
    args = parser.parse_args()

    restore_hidden_files(HERE)
    cfg = json.loads(Path(args.config).read_text())
    specs = json.loads((HERE / "instances_test.json").read_text())
    profile_path = Path(args.profile)
    profile_all = json.loads(profile_path.read_text()) if profile_path.exists() else {}
    out_path = Path(args.output)
    routers, problems = discover_routers(Path(args.routers_dir))

    def write(scores):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_suffix(".tmp")
        with tmp.open("w") as f:
            json.dump(scores, f, indent=2)
            f.write("\n")
        os.replace(tmp, out_path)

    # Skeleton first: every required or registered entry starts as failed.
    scores = {"_slice": SLICE, "experiments": {}}
    for exp_name, exp_cfg in cfg["experiments"].items():
        names = set(exp_cfg["required_entries"]) | {n for n, s in routers.items() if exp_name in s["experiments"]}
        names |= {n for n in problems}
        scores["experiments"][exp_name] = {
            "_slice": SLICE,
            "results": {n: failed_entry() for n in sorted(names)},
            "_diagnostics": {},
        }
    write(scores)

    workdir = Path(tempfile.mkdtemp(prefix="pac_eval_test_"))
    new_profile = dict(profile_all)
    try:
        for exp_name, exp_cfg in cfg["experiments"].items():
            instances = [Instance(s) for s in specs[exp_name]]
            trials = int(cfg["trials"])
            runs = evaluate_experiment(exp_name, exp_cfg, instances, routers, cfg, args, workdir)
            exp_scores = scores["experiments"][exp_name]
            if args.write_reference_profile:
                prof = {}
                for run in runs:
                    if run.name in exp_cfg["reference_entries"] and run.failed is None:
                        prof[run.name] = {
                            iid: [[round(x, 9) for x in cell] for cell in cells] for iid, cells in run.ex.items()
                        }
                new_profile[exp_name] = prof
                profile = prof
            else:
                profile = profile_all.get(exp_name, {})
            for name, why in problems.items():
                exp_scores["_diagnostics"][name] = why
            for run in runs:
                if run.failed is not None:
                    exp_scores["results"][run.name] = failed_entry()
                    exp_scores["_diagnostics"][run.name] = run.failed
                    continue
                m = metrics_for(run, instances, trials)
                reason = mean_gap_failure(run, instances, trials, float(cfg["mean_gap_tolerance"]))
                if reason is None:
                    reason = safety_gate(run, instances, profile, cfg["safety_gate"], trials)
                if reason is not None:
                    exp_scores["results"][run.name] = failed_entry(m)
                    exp_scores["_diagnostics"][run.name] = reason
                else:
                    m["run_failed"] = 0.0
                    exp_scores["results"][run.name] = m
                    exp_scores["_diagnostics"][run.name] = "ok"
            write(scores)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    if args.write_reference_profile:
        with profile_path.open("w") as f:
            json.dump(new_profile, f, separators=(",", ":"))
            f.write("\n")
    write(scores)


if __name__ == "__main__":
    main()
