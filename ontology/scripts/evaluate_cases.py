#!/usr/bin/env python3
"""Evaluate the labelled boundary cases against the real reasoner output.

Inputs:
  * ontology/cases/expected_outcomes.json  - expectations written from RULE_CONTRACT.md
  * ontology/marketing_research_ontology_rev1_cases.owl - asserted case graph
  * <results>/pellet.log, run.json, inferred.owl - Pellet run (run_pellet_check.py)
  * queries/rev1_cq5..cq9 - SPARQL checks for decision chains, approval conflicts and literal offsets
Outputs (in --out-dir, default = results dir): case_evaluation.json and case_evaluation.md.

Binding: the evaluation is only performed when the SHA-256 of the case file equals the
inputSha256 recorded in the reasoner log and run.json, the run finished (result=OK) and the
ontology was consistent; the report records the SHA-256 of every artifact it used.
Context check: the full sets of inferred pairs/types for all case subjects (except the
out-of-contract case) are compared with the expected sets; any extra pair fails the evaluation.
Exit codes: 0 all expectations met; 1 mismatch or extra inference; 2 evidence not bound to input.
Only the reasoner log/inferred graph provide observed rule results; nothing is simulated here.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import rdflib


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE = "http://example.org/marketing-research-ontology#"
MR = rdflib.Namespace(BASE)
QUERY_FILES = {
    "cq5": "rev1_cq5_decision_chain.rq",
    "cq6": "rev1_cq6_incomplete_decisions.rq",
    "cq7": "rev1_cq7_approved_blocks_with_violation.rq",
    "cq9": "rev1_cq9_datetime_literals_with_offset.rq",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local(value) -> str:
    text = str(value)
    return text[len(BASE):] if text.startswith(BASE) else text


def parse_log(log_path: Path) -> dict:
    parsed = {"props": set(), "types": set(), "meta": {}}
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("prop "):
            _, subject, prop, value = line.split(" ", 3)
            parsed["props"].add((subject, prop, value))
        elif line.startswith("type "):
            _, subject, cls = line.split(" ", 2)
            parsed["types"].add((subject, cls))
        elif "=" in line and not line.startswith("#"):
            key, _, value = line.partition("=")
            parsed["meta"][key.strip()] = value.strip()
    return parsed


def run_query(graph: rdflib.Graph, name: str) -> list[dict]:
    text = (PROJECT_ROOT / "queries" / name).read_text(encoding="utf-8")
    result = graph.query(text)
    return [{str(v): (None if row[v] is None else local(row[v])) for v in result.vars} for row in result]


def metrics(counts: dict) -> dict:
    tp, fp, fn = counts["TP"], counts["FP"], counts["FN"]
    return {"precision": tp / (tp + fp) if (tp + fp) else None, "recall": tp / (tp + fn) if (tp + fn) else None}


def outcome(expected: bool, observed: bool) -> str:
    if expected and observed:
        return "TP"
    if observed and not expected:
        return "FP"
    if expected and not observed:
        return "FN"
    return "TN"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", default=str(PROJECT_ROOT / "ontology" / "cases" / "expected_outcomes.json"))
    parser.add_argument("--cases", default=str(PROJECT_ROOT / "ontology" / "marketing_research_ontology_rev1_cases.owl"))
    parser.add_argument("--results", default=str(PROJECT_ROOT / "ontology" / "results" / "rev1_cases"))
    parser.add_argument("--out-dir", default=None, help="Where to write case_evaluation.{json,md} (default: results dir)")
    args = parser.parse_args()

    expected_path, cases_path, results_dir = Path(args.expected), Path(args.cases), Path(args.results)
    out_dir = Path(args.out_dir) if args.out_dir else results_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path, run_path, inferred_path = results_dir / "pellet.log", results_dir / "run.json", results_dir / "inferred.owl"

    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    log = parse_log(log_path)
    run_meta = json.loads(run_path.read_text(encoding="utf-8")) if run_path.exists() else {}
    cases_sha = sha256(cases_path)

    log_sha = sha256(log_path)
    inferred_sha = sha256(inferred_path) if inferred_path.exists() else None
    binding = {
        "cases_sha256": cases_sha,
        "log_inputSha256": log["meta"].get("inputSha256"),
        "run_json_inputSha256": run_meta.get("inputSha256"),
        "log_result": log["meta"].get("result"),
        "log_consistent": log["meta"].get("consistent"),
        "inferred_present": inferred_path.exists(),
        # log and inferred graph must be the outputs recorded by the same run (run.json written by run_pellet_check.py)
        "run_json_logSha256": run_meta.get("logSha256"),
        "log_sha256": log_sha,
        "run_json_inferredSha256": run_meta.get("inferredSha256"),
        "inferred_sha256": inferred_sha,
    }
    binding["same_run"] = bool(run_meta.get("logSha256")) and run_meta.get("logSha256") == log_sha \
        and bool(run_meta.get("inferredSha256")) and run_meta.get("inferredSha256") == inferred_sha
    binding["ok"] = (
        binding["log_inputSha256"] == cases_sha
        and binding["run_json_inputSha256"] == cases_sha
        and binding["log_result"] == "OK"
        and binding["log_consistent"] == "true"
        and binding["inferred_present"]
        and binding["same_run"]
    )
    artifacts = {
        "cases_sha256": cases_sha,
        "expected_sha256": sha256(expected_path),
        "log_sha256": sha256(log_path),
        "run_json_sha256": sha256(run_path) if run_path.exists() else None,
        "inferred_sha256": sha256(inferred_path) if inferred_path.exists() else None,
        "query_sha256": {name: sha256(PROJECT_ROOT / "queries" / name) for name in QUERY_FILES.values()},
    }
    report = {
        "evaluated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).isoformat(timespec="seconds"),
        "expected_file": str(expected_path),
        "cases_file": str(cases_path),
        "results_dir": str(results_dir),
        "binding": binding,
        "artifacts": artifacts,
        "engine": {k: log["meta"].get(k) for k in ["reasonerName", "pelletVersion", "owlapiVersion", "javaVersion", "consistent", "inputSha256", "result"]},
    }
    if not binding["ok"]:
        report["summary"] = {"all_evaluated_cases_ok": False, "reason": "evidence not bound to the current case file or log/inferred are not outputs of the same run (see binding)"}
        (out_dir / "case_evaluation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("EVIDENCE NOT BOUND:", json.dumps(binding, ensure_ascii=False))
        return 2

    asserted = rdflib.Graph().parse(str(cases_path), format="xml")
    full = rdflib.Graph().parse(str(cases_path), format="xml")
    full.parse(str(inferred_path), format="xml")

    # Content consistency between the two evidence files: the derived facts used by the
    # evaluation must be identical in the log and in the inferred graph, independently of the hashes.
    inferred_graph = rdflib.Graph().parse(str(inferred_path), format="xml")
    graph_invalid = {(local(s), local(o)) for s, o in inferred_graph.subject_objects(MR.invalidFor)}
    graph_inapplicable = {(local(s), local(o)) for s, o in inferred_graph.subject_objects(MR.InapplicableMethod)}
    graph_invalid_blocks = {local(s) for s in inferred_graph.subjects(rdflib.RDF.type, MR.InvalidFeature)}
    log_invalid = {(s, v) for s, p, v in log["props"] if p == "invalidFor"}
    log_inapplicable = {(s, v) for s, p, v in log["props"] if p == "InapplicableMethod"}
    log_invalid_blocks = {s for s, c in log["types"] if c == "InvalidFeature"}
    consistency = {
        "invalidFor_only_in_graph": sorted(graph_invalid - log_invalid), "invalidFor_only_in_log": sorted(log_invalid - graph_invalid),
        "InapplicableMethod_only_in_graph": sorted(graph_inapplicable - log_inapplicable), "InapplicableMethod_only_in_log": sorted(log_inapplicable - graph_inapplicable),
        "InvalidFeature_only_in_graph": sorted(graph_invalid_blocks - log_invalid_blocks), "InvalidFeature_only_in_log": sorted(log_invalid_blocks - graph_invalid_blocks),
    }
    consistency["ok"] = all(not v for k, v in consistency.items() if k != "ok")
    report["log_graph_consistency"] = consistency
    if not consistency["ok"]:
        report["summary"] = {"all_evaluated_cases_ok": False, "reason": "derived facts differ between pellet.log and inferred.owl (see log_graph_consistency)"}
        (out_dir / "case_evaluation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("LOG/GRAPH MISMATCH:", json.dumps(consistency, ensure_ascii=False))
        return 2
    asserted_derived = {
        "invalidFor": len(list(asserted.triples((None, MR.invalidFor, None)))),
        "InapplicableMethod": len(list(asserted.triples((None, MR.InapplicableMethod, None)))),
        "InvalidFeature_types": len(list(asserted.triples((None, rdflib.RDF.type, MR.InvalidFeature)))),
    }
    asserted_derived_ok = all(v == 0 for v in asserted_derived.values())

    invalid_pairs = {(s, v) for s, p, v in log["props"] if p == "invalidFor"}
    inapplicable_pairs = {(s, v) for s, p, v in log["props"] if p == "InapplicableMethod"}
    invalid_blocks = {s for s, c in log["types"] if c == "InvalidFeature"}
    report["asserted_derived_predicates_in_input"] = asserted_derived
    report["observed"] = {"invalidFor": sorted(invalid_pairs), "InapplicableMethod": sorted(inapplicable_pairs), "InvalidFeature": sorted(invalid_blocks)}

    # --- rule 2: per-case verdicts ---
    counts_t = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    not_scored_t = {"cases": 0, "false_inferences": 0}
    temporal_rows = []
    for case in expected["temporal"]:
        block, horizon, status = case["block"], case["horizon"], case["status"]
        observed_pair = (block, horizon) in invalid_pairs if horizon else False
        observed_any = sorted(h for b, h in invalid_pairs if b == block)
        observed_class = block in invalid_blocks
        row = {"id": case["id"], "block": block, "horizon": horizon, "status": status,
               "expected_invalidFor": case["expected_invalidFor"], "observed_invalidFor": observed_pair,
               "observed_invalidFor_any_horizon": observed_any,
               "expected_InvalidFeature": case["expected_InvalidFeature"], "observed_InvalidFeature": observed_class}
        if status == "evaluated":
            key = outcome(case["expected_invalidFor"], observed_pair)
            counts_t[key] += 1
            row["outcome"] = key
            row["class_ok"] = observed_class == case["expected_InvalidFeature"]
            row["ok"] = key in ("TP", "TN") and row["class_ok"]
        elif status in ("insufficient_data", "out_of_context"):
            not_scored_t["cases"] += 1
            false_inf = bool(observed_any) or observed_class
            not_scored_t["false_inferences"] += int(false_inf)
            row["outcome"] = "FALSE_INFERENCE" if false_inf else "no_false_inference"
            row["ok"] = not false_inf
        else:
            row["outcome"] = "observation_only"
            row["ok"] = None
        temporal_rows.append(row)

    # --- rule 3: per-case verdicts ---
    counts_g = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    not_scored_g = {"cases": 0, "false_inferences": 0}
    granularity_rows = []
    for case in expected["granularity"]:
        method, dataset, status = case["method"], case["dataset"], case["status"]
        observed_pair = (method, dataset) in inapplicable_pairs
        observed_any = sorted(d for m, d in inapplicable_pairs if m == method)
        row = {"id": case["id"], "method": method, "dataset": dataset, "status": status,
               "expected_inapplicable": case["expected_inapplicable"], "observed_inapplicable": observed_pair,
               "observed_inapplicable_any_dataset": observed_any}
        if status == "evaluated":
            key = outcome(case["expected_inapplicable"], observed_pair)
            counts_g[key] += 1
            row["outcome"] = key
            row["ok"] = key in ("TP", "TN")
        else:
            not_scored_g["cases"] += 1
            false_inf = bool(observed_any)
            not_scored_g["false_inferences"] += int(false_inf)
            row["outcome"] = "FALSE_INFERENCE" if false_inf else "no_false_inference"
            row["ok"] = not false_inf
        granularity_rows.append(row)

    # --- full-set context check: no inferred pair/type outside the expectations ---
    excluded_blocks = {c["block"] for c in expected["temporal"] if c["status"] == "out_of_contract"}
    expected_invalid_pairs = {(c["block"], c["horizon"]) for c in expected["temporal"] if c["status"] == "evaluated" and c["expected_invalidFor"]}
    expected_invalid_blocks = {c["block"] for c in expected["temporal"] if c["expected_InvalidFeature"]}
    expected_inapplicable = {(c["method"], c["dataset"]) for c in expected["granularity"] if c["status"] == "evaluated" and c["expected_inapplicable"]}
    context_violations = {
        "invalidFor_extra_pairs": sorted(p for p in invalid_pairs if p[0] not in excluded_blocks and p not in expected_invalid_pairs),
        "InvalidFeature_extra_blocks": sorted(b for b in invalid_blocks if b not in excluded_blocks and b not in expected_invalid_blocks),
        "InapplicableMethod_extra_pairs": sorted(p for p in inapplicable_pairs if p not in expected_inapplicable),
        "excluded_out_of_contract_blocks": sorted(excluded_blocks),
    }
    context_ok = not (context_violations["invalidFor_extra_pairs"] or context_violations["InvalidFeature_extra_blocks"] or context_violations["InapplicableMethod_extra_pairs"])

    # --- decision chains and query-based checks ---
    cq5, cq6 = run_query(full, QUERY_FILES["cq5"]), run_query(full, QUERY_FILES["cq6"])
    cq7, cq9 = run_query(full, QUERY_FILES["cq7"]), run_query(full, QUERY_FILES["cq9"])
    decision_rows, decisions_ok = [], True
    for case in expected["decisions"]:
        decision = case["decision"]
        rows5 = [r for r in cq5 if r["decision"] == decision]
        missing6 = sorted({r["missing"] for r in cq6 if r["decision"] == decision})
        ok = len(rows5) == case["expected_cq5_rows"] and missing6 == sorted(case["expected_cq6_missing"])
        decisions_ok &= ok
        decision_rows.append({"id": case["id"], "decision": decision, "removed_edge": case["removed_edge"],
                              "expected_cq5_rows": case["expected_cq5_rows"], "observed_cq5_rows": len(rows5),
                              "expected_cq6_missing": sorted(case["expected_cq6_missing"]), "observed_cq6_missing": missing6, "ok": ok})
    t10 = next(c for c in expected["temporal"] if c["id"] == "T10")
    t11 = next(c for c in expected["temporal"] if c["id"] == "T11")
    cq7_ok = any(r["block"] == t10["block"] and r["horizon"] == t10["horizon"] for r in cq7)
    cq9_ok = any(r["subject"] == t11["block"] for r in cq9)
    consistent_ok = log["meta"].get("consistent") == "true"

    per_case_ok = all(r.get("ok") in (True, None) for r in temporal_rows + granularity_rows)
    all_ok = per_case_ok and decisions_ok and cq7_ok and cq9_ok and consistent_ok and context_ok and asserted_derived_ok
    report.update({
        "temporal": temporal_rows,
        "granularity": granularity_rows,
        "decisions": decision_rows,
        "context_violations": context_violations,
        "cq_checks": {"cq5_rows": cq5, "cq6_rows": cq6, "cq7_rows": cq7, "cq9_rows": cq9,
                      "T10_cq7_conflict_reported": cq7_ok, "T10_ontology_consistent": consistent_ok, "T11_cq9_flagged": cq9_ok},
        "summary": {
            "rule2_temporal": {**counts_t, **metrics(counts_t), "not_scored": not_scored_t},
            "rule3_granularity": {**counts_g, **metrics(counts_g), "not_scored": not_scored_g},
            "decision_chain_cases_ok": decisions_ok,
            "context_ok": context_ok,
            "asserted_derived_predicates_in_input": asserted_derived,
            "asserted_derived_ok": asserted_derived_ok,
            "binding_ok": True,
            "log_graph_consistency_ok": True,
            "all_evaluated_cases_ok": all_ok,
        },
    })
    (out_dir / "case_evaluation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    s = report["summary"]
    lines = ["# Оценка размеченных случаев по логу Pellet", "",
             f"Движок: {report['engine']}", "",
             f"Привязка доказательств: SHA файла случаев {cases_sha[:12]}… совпадает с inputSha256 лога и run.json; SHA лога и inferred.owl совпадают с записанными в run.json того же прогона; выводимые факты лога и графа совпадают; result=OK; consistent=true.", "",
             "| ID | Случай | Статус | Ожидание | Наблюдение | Итог |", "| --- | --- | --- | --- | --- | --- |"]
    for e in temporal_rows:
        lines.append(f"| {e['id']} | {e['block']} / {e['horizon']} | {e['status']} | invalidFor={e['expected_invalidFor']}, InvalidFeature={e['expected_InvalidFeature']} | invalidFor={e['observed_invalidFor']} (все горизонты: {e['observed_invalidFor_any_horizon']}), InvalidFeature={e['observed_InvalidFeature']} | {e['outcome']} |")
    for e in granularity_rows:
        lines.append(f"| {e['id']} | {e['method']} / {e['dataset']} | {e['status']} | inapplicable={e['expected_inapplicable']} | inapplicable={e['observed_inapplicable']} (все наборы: {e['observed_inapplicable_any_dataset']}) | {e['outcome']} |")
    for e in decision_rows:
        lines.append(f"| {e['id']} | {e['decision']} ({e['removed_edge']}) | SPARQL | CQ5 строк={e['expected_cq5_rows']}, CQ6={e['expected_cq6_missing']} | CQ5 строк={e['observed_cq5_rows']}, CQ6={e['observed_cq6_missing']} | {'ok' if e['ok'] else 'MISMATCH'} |")
    lines += ["", "## Итоги", "",
              f"- Правило 2 (пары блок–горизонт, оценённые): TP={s['rule2_temporal']['TP']}, FP={s['rule2_temporal']['FP']}, FN={s['rule2_temporal']['FN']}, TN={s['rule2_temporal']['TN']}; precision={s['rule2_temporal']['precision']}, recall={s['rule2_temporal']['recall']}; не оценённых/вне контекста: {not_scored_t['cases']}, ложных выводов среди них: {not_scored_t['false_inferences']}.",
              f"- Правило 3 (пары метод–набор, оценённые): TP={s['rule3_granularity']['TP']}, FP={s['rule3_granularity']['FP']}, FN={s['rule3_granularity']['FN']}, TN={s['rule3_granularity']['TN']}; precision={s['rule3_granularity']['precision']}, recall={s['rule3_granularity']['recall']}; не оценённых/вне контекста: {not_scored_g['cases']}, ложных выводов среди них: {not_scored_g['false_inferences']}.",
              f"- Цепочки решений D01–D{len(decision_rows):02d} по CQ5/CQ6: {'все совпали' if decisions_ok else 'есть расхождения'}.",
              f"- Полные множества выведенных пар (кроме T11): лишних invalidFor={context_violations['invalidFor_extra_pairs']}, лишних InvalidFeature={context_violations['InvalidFeature_extra_blocks']}, лишних InapplicableMethod={context_violations['InapplicableMethod_extra_pairs']} → {'нарушений контекста нет' if context_ok else 'НАРУШЕНИЕ КОНТЕКСТА'}.",
              f"- T10: онтология непротиворечива = {consistent_ok}; конфликт разметки возвращён CQ7 = {cq7_ok}. T11: литерал со смещением обнаружен CQ9 = {cq9_ok}; наблюдение движка: invalidFor={[e['observed_invalidFor_any_horizon'] for e in temporal_rows if e['id'] == 'T11'][0]} (в метрики не входит).",
              f"- Выводимые предикаты во входном ABox: {asserted_derived} → {'ok' if asserted_derived_ok else 'ОШИБКА: выводы утверждены во входе'}.",
              f"- Общий итог: {'все оценённые случаи совпали с контрактом' if all_ok else 'ЕСТЬ РАСХОЖДЕНИЯ'}."]
    (out_dir / "case_evaluation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-8:]))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
