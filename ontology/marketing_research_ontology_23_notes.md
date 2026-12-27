# Notes: marketing_research_ontology_23.owl

## Scope

This file records implementation notes for `ontology/marketing_research_ontology_23.owl`.

The ontology is the MVP-23 version from:

- `docs/PRD_ontological_project_protege_23_classes.md`
- `docs/functional_spec_ontological_model_protege_23_classes.md`

## Implemented Structure

- Protégé target: Protégé 5.6.1.
- Ontology IRI: `http://example.org/marketing-research-ontology`.
- Prefix: `http://example.org/marketing-research-ontology#`.
- 23 named classes.
- 34 MVP individuals.
- 12 base object properties.
- 1 validation object property: `InapplicableMethod`.
- 6 data properties.
- Annotation properties: `hasFCMConcept`, `generatesFeatureBlock`, `sourceDocument`.

## Normalization Rules Preserved

- `FeatureBlock` is not a named class; it is an `rdfs:label` of `JEPAFeatureBlock`.
- `hasMinGranularity` is an object property `Method -> TimeGranularity`, not a data property.
- `InapplicableMethod` is an object property, not a class.
- `CustomerLoyalty` is not a class; it is represented by factor individual `Loyalty`.
- `GA4_WebEvents_DB`, `DS_Web_Events`, `Channel_Organic`, and `JEPA_Daily` are not part of MVP-34.

## SWRL

The OWL file contains two SWRL rules:

- Rule 2 infers `block_future_budget` as `InvalidFeature` because its upper bound is after `ForecastHorizon_2021_01_31`.
- Rule 3 infers `JEPA_Weekly InapplicableMethod DS_Survey_Monthly`.

Rule 3 explicitly includes `appliesTo(?m, ?d)`, so it does not infer `FCM_Adaptive InapplicableMethod DS_Survey_Monthly` in MVP.

## Validation Boundary

Repository tests validate the structural contract and simulate the two rule outcomes from ABox data. The final SWRL materialization still needs to be checked in Protégé 5.6.1 with a SWRL-capable reasoner, preferably Pellet 2.3.1.

## Protégé GUI Check

Manual GUI check in Protégé 5.6.1 confirmed that `ontology/marketing_research_ontology_23.owl` opens with:

- Class count: 23
- Object property count: 13
- Data property count: 6
- Individual count: 34
- Annotation Property count: 6

## HermiT Headless Check

Headless HermiT 1.4.3.456 check was run with Protégé 5.6.1 runtime jars. HermiT does not support SWRL built-in atoms such as `swrlb:greaterThan`, so the two SWRL rules were stripped for the TBox consistency check.

Result:

- `consistent=true`
- `unsatisfiableClasses=0`
- `swrlRulesStrippedForHermit=2`
- `classCount=23`
- `objectPropertyCount=13`
- `dataPropertyCount=6`
- `individualCount=34`

SWRL materialization for CQ3/CQ4 still requires SWRLTab/Pellet or the repository contract simulation.

## Pellet Plugin

Pellet was installed into the local Protégé 5.6.1 distribution:

```text
<protege>/plugins/com.clarkparsia.protege.plugin.pellet.jar
```

Source:

```text
https://raw.githubusercontent.com/stardog-union/pellet/master/protege/plugin/com.clarkparsia.protege.plugin.pellet.jar
```

SHA256:

```text
EECE39453D69EE12C23BB463882DFF72471869A7BCB6374F89D992B82D044F25
```

Protégé log confirms plugin loading:

```text
Plugin: Pellet Reasoner Plug-in (2.2.0)
```

Pellet reasoner run was confirmed by Protégé log:

```text
Running Reasoner
Pre-computing inferences:
  - class hierarchy
  - object property hierarchy
  - data property hierarchy
  - class assertions
  - object property assertions
  - same individuals
Ontologies processed in 370 ms by Pellet
```

## Protégé SPARQL Plugin

The bundled classic `SPARQL Query Plugin (3.0.0)` failed in Protégé 5.6.1 with:

```text
java.lang.NoSuchMethodError: org.semanticweb.owlapi.rdf.model.AbstractTranslator.<init>(...)
```

It was disabled by renaming:

```text
<protege>/plugins/sparql-query-plugin-3.0.0.jar.disabled
```

The compatible `Snap SPARQL Query` view plugin was installed instead:

```text
<protege>/plugins/snap-sparql-query-plugin.jar
```

Source:

```text
https://raw.github.com/protegeproject/autoupdate/master/snap-sparql-query/6.0.0/snap-sparql-query-plugin.jar
```

SHA256:

```text
49E953BC5D4022CBB5931BACB7D64E555C94ABF4B8F0FF346A0A4EA223F064DD
```

After restarting Protégé, use `Window -> Views -> Query views -> Snap SPARQL Query` for CQ1-CQ4.
Use the standard query files from `queries\*.rq`; Snap SPARQL accepts their `PREFIX` declarations.
Start Pellet first with `Reasoner -> Pellet` and `Reasoner -> Start reasoner`, then reopen the Snap view if its log says `Using Protégé Null Reasoner reasoner`.

Manual Protégé validation with Pellet active and the standard `queries\*.rq` files confirmed the expected CQ1-CQ4 results:

- CQ1: `ERP_Sales_DB`, `CRM_Loyalty_DB`
- CQ2: `BudgetLevel`, `Loyalty`, `PriceAttractiveness`
- CQ3: `block_future_budget`
- CQ4: `JEPA_Weekly DS_Survey_Monthly`

## Local Test Command

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
