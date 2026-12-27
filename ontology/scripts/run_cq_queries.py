#!/usr/bin/env python3
"""Execute the rev1 competency-question SPARQL files on an ontology graph.

The graph is the asserted RDF/XML file plus, optionally, the inferred axioms exported by
run_pellet_check.py. With --compare-asserted the script also runs every query on the asserted
graph alone, so the report shows which questions require reasoning.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path

import rdflib


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE = "http://example.org/marketing-research-ontology#"


def local(value) -> str:
    text = str(value)
    if text.startswith(BASE):
        return text[len(BASE):]
    return text


def load_graph(paths: list[Path]) -> rdflib.Graph:
    graph = rdflib.Graph()
    for path in paths:
        graph.parse(str(path), format="xml")
    return graph


def run_query(graph: rdflib.Graph, query_text: str) -> list[dict]:
    result = graph.query(query_text)
    rows = []
    for binding in result:
        row = {}
        for variable in result.vars:
            value = binding[variable]
            row[str(variable)] = None if value is None else local(value)
        rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run rev1 CQ queries on asserted (+ inferred) graph.")
    parser.add_argument("--ontology", required=True)
    parser.add_argument("--inferred", default=None, help="Inferred axioms RDF/XML from run_pellet_check.py")
    parser.add_argument("--queries", default="rev1_cq*.rq", help="Glob inside queries/")
    parser.add_argument("--out", required=True, help="Output JSON path")
    parser.add_argument("--compare-asserted", action="store_true")
    args = parser.parse_args()

    ontology = Path(args.ontology)
    sources = [ontology]
    if args.inferred:
        sources.append(Path(args.inferred))
    graph = load_graph(sources)
    asserted_only = load_graph([ontology]) if args.compare_asserted and args.inferred else None

    report = {
        "run_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).isoformat(timespec="seconds"),
        "ontology": str(ontology),
        "ontologySha256": hashlib.sha256(ontology.read_bytes()).hexdigest(),
        "inferred": args.inferred,
        "inferredSha256": hashlib.sha256(Path(args.inferred).read_bytes()).hexdigest() if args.inferred else None,
        "triples_asserted_plus_inferred": len(graph),
        "queries": {},
    }
    for query_path in sorted((PROJECT_ROOT / "queries").glob(args.queries)):
        text = query_path.read_text(encoding="utf-8")
        rows = run_query(graph, text)
        entry = {"file": f"queries/{query_path.name}", "querySha256": hashlib.sha256(query_path.read_bytes()).hexdigest(),
                 "rows": rows, "row_count": len(rows)}
        if asserted_only is not None:
            asserted_rows = run_query(asserted_only, text)
            entry["rows_asserted_only"] = asserted_rows
            entry["requires_inference"] = asserted_rows != rows
        report["queries"][query_path.name] = entry
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, entry in report["queries"].items():
        flag = ""
        if "requires_inference" in entry:
            flag = " [requires inference]" if entry["requires_inference"] else " [asserted only]"
        print(f"{name}: {entry['row_count']} rows{flag}")
        for row in entry["rows"]:
            print("   ", row)


if __name__ == "__main__":
    main()
