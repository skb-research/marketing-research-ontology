#!/usr/bin/env python3
"""Build the ablation input: historical MVP-23 ontology plus one extra forecast horizon.

The MVP rule 2 has no join between the block and the horizon, so adding a second horizon with an
earlier cutoff must (by the SWRL semantics) mark every block whose upper bound exceeds that cutoff.
With the MVP disjointness ValidFeature/InvalidFeature this makes the ontology inconsistent.
The file is written to ontology/cases/mvp23_two_horizons.owl; the MVP file itself is untouched.
"""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE = PROJECT_ROOT / "ontology" / "marketing_research_ontology_23.owl"
TARGET = PROJECT_ROOT / "ontology" / "cases" / "mvp23_two_horizons.owl"

EXTRA = """  <owl:NamedIndividual rdf:about="http://example.org/marketing-research-ontology#ForecastHorizon_2021_01_15">
    <rdfs:label>ForecastHorizon_2021_01_15</rdfs:label>
    <rdfs:comment>Ablation only: second horizon with an earlier cutoff added to the unchanged MVP-23 ABox.</rdfs:comment>
    <rdf:type rdf:resource="http://example.org/marketing-research-ontology#ForecastHorizon"/>
    <mr:hasCutoffTime rdf:datatype="http://www.w3.org/2001/XMLSchema#dateTime">2021-01-15T23:59:59</mr:hasCutoffTime>
  </owl:NamedIndividual>

"""


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    marker = '  <swrl:Imp rdf:about="http://example.org/marketing-research-ontology#Rule2_InvalidFeatureAfterCutoff">'
    if marker not in text:
        raise SystemExit("MVP-23 rule 2 marker not found; MVP file changed?")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text.replace(marker, EXTRA + marker, 1), encoding="utf-8")
    print(f"written {TARGET}")


if __name__ == "__main__":
    main()
