"""Contract tests for revision 1 of the ontology (minimal answer to the review).

These tests check the generated artifacts and the saved reasoner/query results. They do not
simulate SWRL: rule outcomes are read from ontology/results/*/pellet.log written by
ontology/scripts/run_pellet_check.py (real Pellet run) and from the CQ results JSON.
Saved evidence is bound to the current inputs by SHA-256 and negative tests show that
stale inputs and unlisted inferred pairs are rejected.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ONTOLOGY_PATH = PROJECT_ROOT / "ontology" / "marketing_research_ontology_rev1.owl"
CASES_PATH = PROJECT_ROOT / "ontology" / "marketing_research_ontology_rev1_cases.owl"
EXPECTED_PATH = PROJECT_ROOT / "ontology" / "cases" / "expected_outcomes.json"
RESULTS_DIR = PROJECT_ROOT / "ontology" / "results"
QUERIES_DIR = PROJECT_ROOT / "queries"
EVALUATOR = PROJECT_ROOT / "ontology" / "scripts" / "evaluate_cases.py"

BASE = "http://example.org/marketing-research-ontology#"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
OWL = "http://www.w3.org/2002/07/owl#"
SWRL = "http://www.w3.org/2003/11/swrl#"
RDF_ABOUT = f"{{{RDF}}}about"
RDF_RESOURCE = f"{{{RDF}}}resource"

EXPECTED_CLASSES = {
    "ResearchProject", "ResearchGoal", "Hypothesis", "DataSource", "Dataset", "Indicator", "Factor", "KPI",
    "Method", "Insight", "Decision", "BuyerPersona", "ValidFeature", "InvalidFeature", "TimeInterval",
    "TimeGranularity", "ForecastHorizon", "Action", "Campaign", "CustomerSegment", "Product", "Channel",
    "JEPAFeatureBlock",
}
EXPECTED_OBJECT_PROPERTIES = {
    "hasGoal", "tests", "materializes", "derivedFrom", "operationalizedBy", "measures", "affects", "appliesTo",
    "hasGranularity", "hasMinGranularity", "justifies", "implements", "InapplicableMethod",
    "producedBy", "addresses", "evaluatedBy", "usedForHorizon", "invalidFor", "generatesFeatureBlock",
}
EXPECTED_DATA_PROPERTIES = {
    "hasRank", "hasTimeUpperBound", "hasTimeLowerBound", "hasCutoffTime", "hasWindowDays", "hasUnit", "hasSourceReference",
}
EXPECTED_ANNOTATION_PROPERTIES = {
    "hasFCMConcept", "sourceDocument", "ufoDistinction", "answersCompetencyQuestion", "hasCompetencyQuestion", "temporalConvention",
}
TABLE6_INDIVIDUALS = {
    "Household_1042", "DS_Trans_Daily", "Camp_TypeB_Jan", "CouponRedemptionRate", "Prod_4721", "Segment_HighIncome",
    "SalesAmount", "KPI_SalesVolume", "Channel_Web", "DS_Web_Events", "Channel_Organic", "GA4_WebEvents_DB",
}
DERIVED_PREDICATES = {"invalidFor", "InapplicableMethod"}
EXPECTED_CQ_ROWS = {
    "rev1_cq1_sources_for_hypothesis.rq": [{"source": "CRM_Loyalty_DB"}, {"source": "ERP_Sales_DB"}],
    "rev1_cq2_factors_for_kpi.rq": [{"factor": "BudgetLevel"}, {"factor": "Loyalty"}, {"factor": "PriceAttractiveness"}],
    "rev1_cq3_invalid_feature_blocks.rq": [{"block": "block_future_budget", "horizon": "ForecastHorizon_2021_01_31"}],
    "rev1_cq4_inapplicable_methods.rq": [{"method": "JEPA_Weekly", "dataset": "DS_Survey_Monthly"}],
    "rev1_cq6_incomplete_decisions.rq": [],
    "rev1_cq7_approved_blocks_with_violation.rq": [],
    "rev1_cq8_feature_blocks_by_indicator.rq": [
        {"indicator": "CampaignBudget", "block": "block_future_budget"},
        {"indicator": "CompetitorPrice", "block": "block_c14"},
        {"indicator": "SalesAmount", "block": "block_d7"},
        {"indicator": "SalesAmount", "block": "block_w4"},
    ],
    "rev1_cq9_datetime_literals_with_offset.rq": [],
}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local(iri):
    return iri[len(BASE):] if iri.startswith(BASE) else iri


class Rev1Structure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ET.parse(ONTOLOGY_PATH).getroot()
        cls.cases_root = ET.parse(CASES_PATH).getroot()

    def entities(self, root, kind):
        return {local(e.attrib[RDF_ABOUT]) for e in root.findall(f"{{{OWL}}}{kind}") if e.attrib.get(RDF_ABOUT, "").startswith(BASE)}

    def individual(self, root, name):
        for e in root.findall(f"{{{OWL}}}NamedIndividual"):
            if e.attrib.get(RDF_ABOUT) == BASE + name:
                return e
        raise AssertionError(f"individual not found: {name}")

    def test_signature_matches_contract(self):
        self.assertEqual(EXPECTED_CLASSES, self.entities(self.root, "Class"))
        self.assertEqual(EXPECTED_OBJECT_PROPERTIES, self.entities(self.root, "ObjectProperty"))
        self.assertEqual(EXPECTED_DATA_PROPERTIES, self.entities(self.root, "DatatypeProperty"))
        self.assertEqual(EXPECTED_ANNOTATION_PROPERTIES, self.entities(self.root, "AnnotationProperty"))
        self.assertEqual(37, len(self.entities(self.root, "NamedIndividual")))
        self.assertEqual(71, len(self.entities(self.cases_root, "NamedIndividual")))
        self.assertEqual(self.entities(self.root, "Class"), self.entities(self.cases_root, "Class"))

    def test_version_iri_and_no_disjointness(self):
        ontology = self.root.find(f"{{{OWL}}}Ontology")
        version = ontology.find(f"{{{OWL}}}versionIRI").attrib[RDF_RESOURCE]
        self.assertEqual("http://example.org/marketing-research-ontology/rev1", version)
        self.assertEqual([], self.root.findall(f".//{{{OWL}}}disjointWith"))
        self.assertGreaterEqual(len(ontology.findall(f"{{{BASE}}}hasCompetencyQuestion")), 9)
        self.assertIsNotNone(ontology.find(f"{{{BASE}}}temporalConvention"))

    def test_rule2_joins_block_and_horizon_with_binary_head(self):
        rules = {local(r.attrib[RDF_ABOUT]): r for r in self.root.findall(f"{{{SWRL}}}Imp")}
        self.assertEqual({"Rule2_InvalidFeatureForHorizon", "Rule3_InapplicableMethodByGranularity"}, set(rules))
        rule2 = rules["Rule2_InvalidFeatureForHorizon"]
        body_props = [local(a.find(f"{{{SWRL}}}propertyPredicate").attrib[RDF_RESOURCE])
                      for a in rule2.find(f"{{{SWRL}}}body").findall(f"{{{SWRL}}}IndividualPropertyAtom")]
        self.assertEqual(["usedForHorizon"], body_props)
        head = rule2.find(f"{{{SWRL}}}head")
        head_atom = head.find(f"{{{SWRL}}}IndividualPropertyAtom")
        self.assertIsNotNone(head_atom)
        self.assertEqual("invalidFor", local(head_atom.find(f"{{{SWRL}}}propertyPredicate").attrib[RDF_RESOURCE]))
        self.assertIsNone(head.find(f"{{{SWRL}}}ClassAtom"))

    def test_general_axiom_derives_invalid_feature(self):
        found = False
        for restriction in self.root.findall(f"{{{OWL}}}Restriction"):
            on_property = restriction.find(f"{{{OWL}}}onProperty")
            sub = restriction.find(f"{{{RDFS}}}subClassOf")
            if on_property is not None and sub is not None and local(on_property.attrib.get(RDF_RESOURCE, "")) == "invalidFor":
                self.assertEqual("InvalidFeature", local(sub.attrib[RDF_RESOURCE]))
                found = True
        self.assertTrue(found)

    def test_decision_insight_action_restrictions(self):
        def restriction_props(class_name):
            for cls in self.root.findall(f"{{{OWL}}}Class"):
                if cls.attrib.get(RDF_ABOUT) == BASE + class_name:
                    props = set()
                    for sub in cls.findall(f"{{{RDFS}}}subClassOf"):
                        restriction = sub.find(f"{{{OWL}}}Restriction")
                        if restriction is None:
                            continue
                        on_property = restriction.find(f"{{{OWL}}}onProperty")
                        inverse = on_property.find(f".//{{{OWL}}}inverseOf")
                        props.add("inverse " + local(inverse.attrib[RDF_RESOURCE]) if inverse is not None else local(on_property.attrib[RDF_RESOURCE]))
                    return props
            raise AssertionError(class_name)

        self.assertEqual({"inverse justifies", "implements", "evaluatedBy"}, restriction_props("Decision"))
        self.assertEqual({"producedBy", "addresses"}, restriction_props("Insight"))
        self.assertEqual({"inverse implements"}, restriction_props("Action"))

    def test_derived_predicates_are_not_asserted(self):
        for root in (self.root, self.cases_root):
            for individual in root.findall(f"{{{OWL}}}NamedIndividual"):
                for child in individual:
                    self.assertNotIn(local(child.tag.replace("{" + BASE + "}", BASE)), DERIVED_PREDICATES)
                types = {local(t.attrib[RDF_RESOURCE]) for t in individual.findall(f"{{{RDF}}}type")}
                self.assertNotIn("InvalidFeature", types)

    def test_demo_abox_edits(self):
        w4 = self.individual(self.root, "block_w4")
        self.assertEqual("28", w4.find(f"{{{BASE}}}hasWindowDays").text)
        h1 = self.individual(self.root, "Hypothesis_H1")
        self.assertEqual({"SalesAmount", "CampaignBudget"}, {local(e.attrib[RDF_RESOURCE]) for e in h1.findall(f"{{{BASE}}}operationalizedBy")})
        for block in ["block_d7", "block_w4", "block_c14", "block_future_budget"]:
            self.assertEqual("ForecastHorizon_2021_01_31", local(self.individual(self.root, block).find(f"{{{BASE}}}usedForHorizon").attrib[RDF_RESOURCE]))
        sales = self.individual(self.root, "SalesAmount")
        self.assertEqual({"block_d7", "block_w4"}, {local(e.attrib[RDF_RESOURCE]) for e in sales.findall(f"{{{BASE}}}generatesFeatureBlock")})
        insight = self.individual(self.root, "Insight_PromoSalesImpact")
        self.assertEqual("FCM_Adaptive", local(insight.find(f"{{{BASE}}}producedBy").attrib[RDF_RESOURCE]))
        self.assertEqual("Hypothesis_H1", local(insight.find(f"{{{BASE}}}addresses").attrib[RDF_RESOURCE]))
        decision = self.individual(self.root, "Decision_TargetedPromoIncrease")
        self.assertEqual("KPI_SalesVolume", local(decision.find(f"{{{BASE}}}evaluatedBy").attrib[RDF_RESOURCE]))
        self.assertTrue(TABLE6_INDIVIDUALS.issubset(self.entities(self.root, "NamedIndividual")))
        for name in ["CampaignBudget", "CompetitorPrice"]:
            self.assertIn("синтетический", self.individual(self.root, name).find(f"{{{BASE}}}hasSourceReference").text)

    def test_expected_outcomes_reference_existing_case_individuals(self):
        expected = json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
        individuals = self.entities(self.cases_root, "NamedIndividual")
        for case in expected["temporal"]:
            self.assertIn(case["block"], individuals)
            if case["horizon"]:
                self.assertIn(case["horizon"], individuals)
        for case in expected["granularity"]:
            self.assertIn(case["method"], individuals)
            self.assertIn(case["dataset"], individuals)
        self.assertEqual(10, len(expected["decisions"]))
        for case in expected["decisions"]:
            self.assertIn(case["decision"], individuals)

    def test_cq6_has_complete_chain_branch(self):
        text = (QUERIES_DIR / "rev1_cq6_incomplete_decisions.rq").read_text(encoding="utf-8")
        self.assertIn('BIND("completeChain" AS ?missing)', text)
        for edge in ["materializes", "operationalizedBy", "derivedFrom", "measures", "affects"]:
            self.assertIn(edge, text)


class Rev1SavedResults(unittest.TestCase):
    """Saved reasoner/query evidence must be bound to the current inputs."""

    def test_pellet_logs_record_real_engine_and_expected_demo_inferences(self):
        log = (RESULTS_DIR / "rev1_demo" / "pellet.log").read_text(encoding="utf-8")
        self.assertIn("reasonerName=Pellet", log)
        self.assertIn("consistent=true", log)
        self.assertIn("result=OK", log)
        self.assertIn("swrlRules=2", log)
        self.assertIn(f"inputSha256={sha256(ONTOLOGY_PATH)}", log)
        self.assertIn("prop block_future_budget invalidFor ForecastHorizon_2021_01_31", log)
        self.assertIn("type block_future_budget InvalidFeature", log)
        self.assertIn("prop JEPA_Weekly InapplicableMethod DS_Survey_Monthly", log)
        for block in ["block_d7", "block_w4", "block_c14"]:
            self.assertNotIn(f"prop {block} invalidFor", log)
        run = json.loads((RESULTS_DIR / "rev1_demo" / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(run["inputSha256"], sha256(ONTOLOGY_PATH))
        cases_log = (RESULTS_DIR / "rev1_cases" / "pellet.log").read_text(encoding="utf-8")
        self.assertIn(f"inputSha256={sha256(CASES_PATH)}", cases_log)

    def test_case_evaluation_bound_to_current_files_and_all_ok(self):
        evaluation = json.loads((RESULTS_DIR / "rev1_cases" / "case_evaluation.json").read_text(encoding="utf-8"))
        artifacts = evaluation["artifacts"]
        self.assertEqual(artifacts["cases_sha256"], sha256(CASES_PATH))
        self.assertEqual(artifacts["expected_sha256"], sha256(EXPECTED_PATH))
        self.assertEqual(artifacts["log_sha256"], sha256(RESULTS_DIR / "rev1_cases" / "pellet.log"))
        self.assertEqual(artifacts["inferred_sha256"], sha256(RESULTS_DIR / "rev1_cases" / "inferred.owl"))
        self.assertEqual(artifacts["run_json_sha256"], sha256(RESULTS_DIR / "rev1_cases" / "run.json"))
        for name, digest in artifacts["query_sha256"].items():
            self.assertEqual(digest, sha256(QUERIES_DIR / name), name)
        self.assertEqual(evaluation["binding"]["log_inputSha256"], sha256(CASES_PATH))
        run = json.loads((RESULTS_DIR / "rev1_cases" / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(run["logSha256"], sha256(RESULTS_DIR / "rev1_cases" / "pellet.log"))
        self.assertEqual(run["inferredSha256"], sha256(RESULTS_DIR / "rev1_cases" / "inferred.owl"))
        self.assertTrue(evaluation["binding"]["same_run"])
        self.assertTrue(evaluation["log_graph_consistency"]["ok"])
        summary = evaluation["summary"]
        self.assertTrue(summary["binding_ok"])
        self.assertTrue(summary["log_graph_consistency_ok"])
        self.assertTrue(summary["all_evaluated_cases_ok"])
        self.assertTrue(summary["context_ok"])
        self.assertTrue(summary["asserted_derived_ok"])
        for rule in ["rule2_temporal", "rule3_granularity"]:
            self.assertEqual(0, summary[rule]["FP"])
            self.assertEqual(0, summary[rule]["FN"])
            self.assertEqual(0, summary[rule]["not_scored"]["false_inferences"])
        self.assertTrue(evaluation["cq_checks"]["T10_cq7_conflict_reported"])
        self.assertTrue(evaluation["cq_checks"]["T11_cq9_flagged"])
        self.assertTrue(all(row["ok"] for row in evaluation["decisions"]))

    def test_cq_results_bound_to_current_files(self):
        results = json.loads((RESULTS_DIR / "rev1_demo" / "cq_results.json").read_text(encoding="utf-8"))
        self.assertEqual(results["ontologySha256"], sha256(ONTOLOGY_PATH))
        self.assertEqual(results["inferredSha256"], sha256(RESULTS_DIR / "rev1_demo" / "inferred.owl"))
        for name, entry in results["queries"].items():
            self.assertEqual(entry["querySha256"], sha256(QUERIES_DIR / name), name)
        for query, rows in EXPECTED_CQ_ROWS.items():
            with self.subTest(query=query):
                self.assertEqual(rows, results["queries"][query]["rows"])
        chain = results["queries"]["rev1_cq5_decision_chain.rq"]["rows"]
        self.assertEqual(2, len(chain))
        for row in chain:
            self.assertEqual("Decision_TargetedPromoIncrease", row["decision"])
            self.assertEqual("FCM_Adaptive", row["method"])
            self.assertEqual("CampaignBudget", row["indicator"])
            self.assertEqual("KPI_SalesVolume", row["kpi"])
        self.assertTrue(results["queries"]["rev1_cq3_invalid_feature_blocks.rq"]["requires_inference"])
        self.assertTrue(results["queries"]["rev1_cq4_inapplicable_methods.rq"]["requires_inference"])
        self.assertFalse(results["queries"]["rev1_cq5_decision_chain.rq"]["requires_inference"])

    def test_scale_series_evidence_is_versioned(self):
        series_path = RESULTS_DIR / "scale" / "series.json"
        series = json.loads(series_path.read_text(encoding="utf-8"))
        for run in series["runs"]:
            self.assertTrue(run.get("input_sha256"))
            for repeat in run["repeats"]:
                log = RESULTS_DIR / "scale" / repeat["log"]
                self.assertTrue(log.exists(), repeat["log"])
                self.assertEqual(repeat["log_sha256"], sha256(log))
                self.assertIn(f"inputSha256={run['input_sha256']}", log.read_text(encoding="utf-8"))
        completed = subprocess.run([sys.executable, str(PROJECT_ROOT / "ontology" / "scripts" / "scale_series.py"), "--verify-inputs"],
                                   cwd=PROJECT_ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)


class Rev1EvaluatorNegative(unittest.TestCase):
    """The evaluator must reject stale evidence and unlisted inferred pairs."""

    def run_evaluator(self, cases, results, out_dir):
        return subprocess.run([sys.executable, str(EVALUATOR), "--cases", str(cases), "--results", str(results), "--out-dir", str(out_dir)],
                              cwd=PROJECT_ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")

    def test_rejects_case_file_that_differs_from_engine_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            stale = Path(tmp) / "cases_modified.owl"
            stale.write_text(CASES_PATH.read_text(encoding="utf-8").replace("2021-01-31T23:59:59", "2030-01-31T23:59:59"), encoding="utf-8")
            completed = self.run_evaluator(stale, RESULTS_DIR / "rev1_cases", Path(tmp) / "out")
            self.assertEqual(2, completed.returncode, completed.stdout + completed.stderr)
            report = json.loads((Path(tmp) / "out" / "case_evaluation.json").read_text(encoding="utf-8"))
            self.assertFalse(report["binding"]["ok"])
            self.assertFalse(report["summary"]["all_evaluated_cases_ok"])

    @staticmethod
    def add_inferred_pair(results, block, horizon):
        """Simulate an engine run that inferred an extra pair: add it consistently to log and graph and re-seal run.json."""
        log = results / "pellet.log"
        log.write_text(log.read_text(encoding="utf-8") + f"prop {block} invalidFor {horizon}\n", encoding="utf-8")
        inferred = results / "inferred.owl"
        extra = (f'    <owl:NamedIndividual rdf:about="http://example.org/marketing-research-ontology#{block}">'
                 f'<mr:invalidFor rdf:resource="http://example.org/marketing-research-ontology#{horizon}"/></owl:NamedIndividual>\n')
        text = inferred.read_text(encoding="utf-8")
        if 'xmlns:mr="' not in text:
            text = text.replace("<rdf:RDF ", '<rdf:RDF xmlns:mr="http://example.org/marketing-research-ontology#" ', 1)
        inferred.write_text(text.replace("</rdf:RDF>", extra + "</rdf:RDF>"), encoding="utf-8")
        run = json.loads((results / "run.json").read_text(encoding="utf-8"))
        run["logSha256"], run["inferredSha256"] = sha256(log), sha256(inferred)
        (results / "run.json").write_text(json.dumps(run), encoding="utf-8")

    def test_detects_unlisted_inferred_pair(self):
        """A pair inferred consistently by the engine but not foreseen by the expectations fails the evaluation."""
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "results"
            shutil.copytree(RESULTS_DIR / "rev1_cases", results)
            self.add_inferred_pair(results, "blk_after", "H_early")
            completed = self.run_evaluator(CASES_PATH, results, Path(tmp) / "out")
            self.assertEqual(1, completed.returncode, completed.stdout + completed.stderr)
            report = json.loads((Path(tmp) / "out" / "case_evaluation.json").read_text(encoding="utf-8"))
            self.assertTrue(report["binding"]["same_run"])
            self.assertTrue(report["log_graph_consistency"]["ok"])
            self.assertEqual([["blk_after", "H_early"]], report["context_violations"]["invalidFor_extra_pairs"])
            self.assertFalse(report["summary"]["context_ok"])
            self.assertFalse(report["summary"]["all_evaluated_cases_ok"])

    def test_rejects_log_edited_after_the_run(self):
        """A log that no longer matches run.json (edited alone) is rejected before evaluation."""
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "results"
            shutil.copytree(RESULTS_DIR / "rev1_cases", results)
            log = results / "pellet.log"
            log.write_text(log.read_text(encoding="utf-8") + "prop blk_after invalidFor H_early\n", encoding="utf-8")
            completed = self.run_evaluator(CASES_PATH, results, Path(tmp) / "out")
            self.assertEqual(2, completed.returncode, completed.stdout + completed.stderr)

    def test_rejects_inferred_graph_edited_after_the_run(self):
        """An extra triple in inferred.owl (log untouched) must be rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "results"
            shutil.copytree(RESULTS_DIR / "rev1_cases", results)
            inferred = results / "inferred.owl"
            extra = ('    <owl:NamedIndividual rdf:about="http://example.org/marketing-research-ontology#blk_after">'
                     '<mr:invalidFor rdf:resource="http://example.org/marketing-research-ontology#H_early"/></owl:NamedIndividual>\n')
            text = inferred.read_text(encoding="utf-8")
            if 'xmlns:mr="' not in text:
                text = text.replace("<rdf:RDF ", '<rdf:RDF xmlns:mr="http://example.org/marketing-research-ontology#" ', 1)
            inferred.write_text(text.replace("</rdf:RDF>", extra + "</rdf:RDF>"), encoding="utf-8")
            completed = self.run_evaluator(CASES_PATH, results, Path(tmp) / "out")
            self.assertEqual(2, completed.returncode, completed.stdout + completed.stderr)
            report = json.loads((Path(tmp) / "out" / "case_evaluation.json").read_text(encoding="utf-8"))
            self.assertFalse(report["binding"]["same_run"])
            self.assertFalse(report["summary"]["all_evaluated_cases_ok"])

    def test_rejects_inferred_graph_from_another_run(self):
        """Inferred.owl of a different run (rev1_demo) with the cases log must be rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "results"
            shutil.copytree(RESULTS_DIR / "rev1_cases", results)
            shutil.copy(RESULTS_DIR / "rev1_demo" / "inferred.owl", results / "inferred.owl")
            completed = self.run_evaluator(CASES_PATH, results, Path(tmp) / "out")
            self.assertEqual(2, completed.returncode, completed.stdout + completed.stderr)

    def test_log_graph_content_check_catches_mismatch_even_with_matching_hashes(self):
        """Content check independent of run.json: forge run.json hashes for an edited graph, still rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "results"
            shutil.copytree(RESULTS_DIR / "rev1_cases", results)
            inferred = results / "inferred.owl"
            extra = ('    <owl:NamedIndividual rdf:about="http://example.org/marketing-research-ontology#blk_after">'
                     '<mr:invalidFor rdf:resource="http://example.org/marketing-research-ontology#H_early"/></owl:NamedIndividual>\n')
            text = inferred.read_text(encoding="utf-8")
            if 'xmlns:mr="' not in text:
                text = text.replace("<rdf:RDF ", '<rdf:RDF xmlns:mr="http://example.org/marketing-research-ontology#" ', 1)
            inferred.write_text(text.replace("</rdf:RDF>", extra + "</rdf:RDF>"), encoding="utf-8")
            run = json.loads((results / "run.json").read_text(encoding="utf-8"))
            run["inferredSha256"] = sha256(inferred)
            (results / "run.json").write_text(json.dumps(run), encoding="utf-8")
            completed = self.run_evaluator(CASES_PATH, results, Path(tmp) / "out")
            self.assertEqual(2, completed.returncode, completed.stdout + completed.stderr)
            report = json.loads((Path(tmp) / "out" / "case_evaluation.json").read_text(encoding="utf-8"))
            self.assertEqual([["blk_after", "H_early"]], report["log_graph_consistency"]["invalidFor_only_in_graph"])

    def test_current_evidence_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            completed = self.run_evaluator(CASES_PATH, RESULTS_DIR / "rev1_cases", Path(tmp) / "out")
            self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
            report = json.loads((Path(tmp) / "out" / "case_evaluation.json").read_text(encoding="utf-8"))
            self.assertTrue(report["binding"]["same_run"])
            self.assertTrue(report["log_graph_consistency"]["ok"])


if __name__ == "__main__":
    unittest.main()
