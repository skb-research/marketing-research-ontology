#!/usr/bin/env python3
"""Indicative scaling series for the rev1 rules on synthetic ABoxes (not a benchmark).

For each requested size the script generates a synthetic ABox with the rev1 TBox and rules
(blocks, horizons, methods, datasets; fixed seed), runs the installed Pellet plug-in headless
through run_pellet_check.py in a separate JVM per repeat, and records timings plus a sanity
check: the number of inferred invalidFor / InapplicableMethod pairs must equal the number
planted by construction. Results: ontology/results/scale/series.json and series.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import random
import statistics
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = PROJECT_ROOT / "ontology" / "scripts"
spec = importlib.util.spec_from_file_location("gen_rev1", SCRIPTS / "generate_marketing_research_ontology_rev1.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


def synthetic_individuals(n_blocks: int, seed: int) -> tuple[dict, dict]:
    rng = random.Random(seed)
    individuals = {}
    n_horizons = max(2, n_blocks // 20)
    cutoffs = []
    for i in range(n_horizons):
        day = 10 + rng.randint(0, 15)
        cutoff = f"2021-01-{day:02d}T23:59:59"
        cutoffs.append(cutoff)
        individuals[f"h{i}"] = {"types": ["ForecastHorizon"], "data": {"hasCutoffTime": [(cutoff, "dateTime")]}}
    planted_invalid = 0
    for i in range(n_blocks):
        h = rng.randrange(n_horizons)
        horizons = [f"h{h}"]
        if rng.random() < 0.05:
            h2 = rng.randrange(n_horizons)
            if h2 != h:
                horizons.append(f"h{h2}")
        leak = rng.random() < 0.2
        day = rng.randint(1, 28) if not leak else rng.randint(1, 28)
        month = 2 if leak else 1
        upper = f"2021-{month:02d}-{day:02d}T23:59:59"
        entry = {"types": ["JEPAFeatureBlock"], "object": {"usedForHorizon": horizons},
                 "data": {"hasTimeUpperBound": [(upper, "dateTime")]}}
        individuals[f"b{i}"] = entry
        for hz in horizons:
            if upper > cutoffs[int(hz[1:])]:
                planted_invalid += 1
    n_methods = max(2, n_blocks // 10)
    n_datasets = max(2, n_blocks // 10)
    granularities = ["gday", "gweek", "gmonth"]
    for name, rank in zip(granularities, ["1", "2", "3"]):
        individuals[name] = {"types": ["TimeGranularity"], "data": {"hasRank": [(rank, "integer")]}}
    dataset_rank = {}
    for i in range(n_datasets):
        g = rng.randrange(3)
        dataset_rank[f"d{i}"] = g
        individuals[f"d{i}"] = {"types": ["Dataset"], "object": {"hasGranularity": [granularities[g]]}}
    planted_inapplicable = 0
    for i in range(n_methods):
        g = rng.randrange(3)
        datasets = rng.sample(list(dataset_rank), k=min(2, n_datasets))
        individuals[f"m{i}"] = {"types": ["Method"], "object": {"hasMinGranularity": [granularities[g]], "appliesTo": datasets}}
        planted_inapplicable += sum(1 for d in datasets if dataset_rank[d] > g)
    planted = {"invalidFor": planted_invalid, "InapplicableMethod": planted_inapplicable,
               "blocks": n_blocks, "horizons": n_horizons, "methods": n_methods, "datasets": n_datasets,
               "individuals": len(individuals)}
    return individuals, planted


def parse_log(path: Path) -> dict:
    meta, invalid, inapplicable = {}, 0, 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("prop ") and " invalidFor " in line:
            invalid += 1
        elif line.startswith("prop ") and " InapplicableMethod " in line:
            inapplicable += 1
        elif "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            meta[k.strip()] = v.strip()
    meta["observed_invalidFor"] = invalid
    meta["observed_InapplicableMethod"] = inapplicable
    return meta


def synthetic_owl_text(size: int, seed: int) -> tuple[str, dict]:
    individuals, planted = synthetic_individuals(size, seed)
    text = gen.build_owl(individuals, gen.ONTOLOGY_IRI + "/scale", gen.ONTOLOGY_IRI + f"/scale/{size}",
                         f"Synthetic scaling ABox {size}", "Synthetic ABox for indicative timing only.", "synthetic scaling case")
    return text, planted


def write_synthetic_owl(size: int, seed: int, path: Path) -> tuple[str, dict]:
    """Reproduce the CRLF bytes of the recorded rev1 inputs on every platform."""
    text, planted = synthetic_owl_text(size, seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\r\n")
    return hashlib.sha256(path.read_bytes()).hexdigest(), planted


def environment() -> dict:
    import os
    import platform
    return {"platform": platform.platform(), "machine": platform.machine(), "cpu_count": os.cpu_count(),
            "python": platform.python_version(), "generator_sha256": hashlib.sha256((SCRIPTS / "generate_marketing_research_ontology_rev1.py").read_bytes()).hexdigest()}


def verify_inputs(series_path: Path) -> int:
    """Regenerate every synthetic input of a saved series and compare SHA-256."""
    series = json.loads(series_path.read_text(encoding="utf-8"))
    bad = []
    temp_dir = PROJECT_ROOT / "temp" / "scale-verify"
    for run in series["runs"]:
        sha, _ = write_synthetic_owl(run["blocks"], series["seed"], temp_dir / f"synthetic_{run['blocks']}.owl")
        ok = sha == run.get("input_sha256")
        print(f"blocks={run['blocks']}: regenerated {sha[:12]}… recorded {str(run.get('input_sha256'))[:12]}… -> {'OK' if ok else 'MISMATCH'}")
        if not ok:
            bad.append(run["blocks"])
    return 1 if bad else 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="100,1000,10000", help="numbers of feature blocks")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=900, help="seconds per run")
    parser.add_argument("--seed", type=int, default=20260906)
    parser.add_argument("--out", default=str(PROJECT_ROOT / "ontology" / "results" / "scale"))
    parser.add_argument("--verify-inputs", action="store_true", help="only regenerate inputs of the saved series and compare SHA-256")
    args = parser.parse_args()
    out_dir = Path(args.out)
    if args.verify_inputs:
        raise SystemExit(verify_inputs(out_dir / "series.json"))
    out_dir.mkdir(parents=True, exist_ok=True)
    runs_dir = out_dir / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = PROJECT_ROOT / "temp" / "scale"
    temp_dir.mkdir(parents=True, exist_ok=True)

    series = {"started": dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).isoformat(timespec="seconds"),
              "seed": args.seed, "repeats": args.repeats, "timeout_s": args.timeout, "environment": environment(),
              "measured_phases": {"consistencyMillis": "createReasoner + isConsistent", "precomputeMillis": "class hierarchy, class assertions, object property assertions",
                                  "queryMillis": "getTypes/getObjectPropertyValues for all local individuals"},
              "evidence": "per-repeat pellet.log and run.json under runs/; synthetic inputs regenerated from seed (verify with --verify-inputs); inferred.owl not kept",
              "runs": []}
    for size in [int(s) for s in args.sizes.split(",")]:
        owl_path = temp_dir / f"synthetic_{size}.owl"
        input_sha, planted = write_synthetic_owl(size, args.seed, owl_path)
        repeats = []
        for r in range(args.repeats):
            name = f"scale_{size}_r{r}"
            command = [sys.executable, str(SCRIPTS / "run_pellet_check.py"), str(owl_path), "--name", name, "--results-dir", str(runs_dir)]
            try:
                completed = subprocess.run(command, capture_output=True, text=True, timeout=args.timeout)
                log_path = runs_dir / name / "pellet.log"
                meta = parse_log(log_path) if log_path.exists() else {}
                inferred = runs_dir / name / "inferred.owl"
                if inferred.exists():
                    inferred.unlink()
                repeats.append({"repeat": r, "exit_code": completed.returncode, "log": f"runs/{name}/pellet.log", "run_json": f"runs/{name}/run.json",
                                "log_sha256": hashlib.sha256(log_path.read_bytes()).hexdigest() if log_path.exists() else None,
                                **{k: meta.get(k) for k in ["inputSha256", "consistent", "consistencyMillis", "precomputeMillis", "queryMillis",
                                                            "logicalAxioms", "inferredAxioms", "observed_invalidFor", "observed_InapplicableMethod"]}})
            except subprocess.TimeoutExpired:
                repeats.append({"repeat": r, "exit_code": None, "timeout": True})
        timed = [x for x in repeats if x.get("consistencyMillis")]
        def median(key):
            values = [int(x[key]) for x in timed if x.get(key) is not None]
            return statistics.median(values) if values else None
        series["runs"].append({
            "blocks": size, "input_sha256": input_sha, "planted": planted, "repeats": repeats,
            "median_consistencyMillis": median("consistencyMillis"),
            "median_precomputeMillis": median("precomputeMillis"),
            "median_queryMillis": median("queryMillis"),
            "sanity_invalidFor_matches": all(x.get("observed_invalidFor") == planted["invalidFor"] for x in timed) if timed else None,
            "sanity_inapplicable_matches": all(x.get("observed_InapplicableMethod") == planted["InapplicableMethod"] for x in timed) if timed else None,
        })
        print(json.dumps(series["runs"][-1], ensure_ascii=False))
    (out_dir / "series.json").write_text(json.dumps(series, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Ориентировочная серия масштабирования (Pellet headless, синтетические ABox)", "",
             f"Seed {args.seed}; повторов {args.repeats} (отдельные JVM); таймаут {args.timeout} с; одна машина. Это не benchmark: значения ориентировочные.", "",
             "| Блоков | Индивидов | Горизонтов | Методов/наборов | Логич. аксиом | Медиана consistency, мс | Медиана precompute, мс | Медиана запросов, мс | Заложено invalidFor / выведено совпало | Заложено InapplicableMethod / совпало |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for run in series["runs"]:
        p = run["planted"]
        first = next((x for x in run["repeats"] if x.get("logicalAxioms")), {})
        lines.append(f"| {run['blocks']} | {p['individuals']} | {p['horizons']} | {p['methods']}/{p['datasets']} | {first.get('logicalAxioms')} | {run['median_consistencyMillis']} | {run['median_precomputeMillis']} | {run['median_queryMillis']} | {p['invalidFor']} / {run['sanity_invalidFor_matches']} | {p['InapplicableMethod']} / {run['sanity_inapplicable_matches']} |")
    (out_dir / "series.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
