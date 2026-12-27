#!/usr/bin/env python3
"""Generate revision 1 of the marketing research ontology (minimal answer to the review).

Outputs (the historical MVP-23 files are never touched):
  ontology/marketing_research_ontology_rev1.owl        TBox + demonstrator ABox + SWRL rules
  ontology/marketing_research_ontology_rev1_cases.owl  same TBox/rules + labelled boundary cases only
  queries/rev1_*.rq                                     competency question queries CQ1-CQ9 + class count
  ontology/marketing_research_ontology_rev1_notes.md   short implementation notes

Semantics are specified in docs/revision/RULE_CONTRACT.md. Inferred facts are never written into
the generated ABox: InvalidFeature, invalidFor and InapplicableMethod appear only as rule/axiom results.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE = "http://example.org/marketing-research-ontology#"
ONTOLOGY_IRI = "http://example.org/marketing-research-ontology"
VERSION_IRI = ONTOLOGY_IRI + "/rev1"
CASES_IRI = ONTOLOGY_IRI + "/rev1-cases"
XSD = "http://www.w3.org/2001/XMLSchema#"
VAR = "urn:swrl:var#"

ONTOLOGY_PATH = PROJECT_ROOT / "ontology" / "marketing_research_ontology_rev1.owl"
CASES_PATH = PROJECT_ROOT / "ontology" / "marketing_research_ontology_rev1_cases.owl"
NOTES_PATH = PROJECT_ROOT / "ontology" / "marketing_research_ontology_rev1_notes.md"
QUERIES_DIR = PROJECT_ROOT / "queries"

# name, layer (ru), meaning (ru), label (en), UFO distinction used at design time (ru)
CLASSES = [
    ("ResearchProject", "исследовательский", "контейнер исследования", "Research project",
     "perdurant: событие/процесс исследования, имеющий временные границы"),
    ("ResearchGoal", "исследовательский", "цель исследования", "Research goal",
     "endurant: интенциональный момент (цель) участников исследования; в OWL — именованная сущность-описание"),
    ("Hypothesis", "исследовательский", "проверяемое утверждение", "Hypothesis",
     "abstract: пропозиция (проверяемое утверждение), не событие и не объект"),
    ("DataSource", "данные", "источник наблюдений", "Data source",
     "endurant: kind (информационная система или набор файлов как объект)"),
    ("Dataset", "данные", "подготовленный набор данных", "Dataset",
     "endurant: kind (информационный объект — подготовленный набор данных)"),
    ("Indicator", "данные", "измеряемая переменная", "Indicator",
     "quality: измеримая характеристика единицы наблюдения; значения индикатора — quale, в демонстраторе не хранятся"),
    ("Factor", "аналитический", "причинный или объясняющий фактор", "Factor",
     "category (non-sortal): аналитическая абстракция без собственного принципа идентичности; не утверждается как sortal"),
    ("KPI", "управленческий", "ключевой показатель эффективности", "KPI",
     "quality: целевая измеримая характеристика бизнеса"),
    ("Method", "аналитический", "аналитическая процедура или модель", "Method",
     "endurant: kind (описание процедуры как информационный объект); в демонстраторе индивиды — конкретные конфигурации, применённые в проекте"),
    ("Insight", "аналитический", "аналитический вывод", "Insight",
     "endurant: kind (информационный объект — результат анализа с пропозициональным содержанием)"),
    ("Decision", "управленческий", "управленческое решение", "Decision",
     "endurant: запись результата акта выбора; сам акт выбора — событие, в модели не различается"),
    ("BuyerPersona", "предметный", "формализованный профиль клиента", "Buyer persona",
     "endurant: kind (информационный объект — описание профиля), не сам человек и не домохозяйство"),
    ("ValidFeature", "аналитический", "признаковый блок, одобренный ручной разметкой", "Approved feature block",
     "role-like: анти-ригидная классификация по внешнему акту одобрения; сортальность обеспечивает JEPAFeatureBlock"),
    ("InvalidFeature", "аналитический", "признаковый блок с нарушением временной корректности", "Invalid feature block",
     "role: анти-ригидная и реляционно зависимая классификация относительно горизонта прогноза; выводится из invalidFor"),
    ("TimeInterval", "данные", "длительность временного окна", "Time interval",
     "abstract: временная величина (quality structure)"),
    ("TimeGranularity", "данные", "уровень временной детализации", "Time granularity",
     "abstract: уровень шкалы измерения времени (quality structure)"),
    ("ForecastHorizon", "данные", "горизонт прогноза и cutoff", "Forecast horizon",
     "endurant: параметр запуска прогноза (cutoff); контекст временной проверки блоков"),
    ("Action", "управленческий", "действие, реализующее решение", "Action",
     "perdurant: событие, реализующее решение"),
    ("Campaign", "предметный", "маркетинговая кампания", "Campaign",
     "perdurant: событие с датами начала и окончания"),
    ("CustomerSegment", "предметный", "сегмент клиентов", "Customer segment",
     "endurant: категория/критерий сегментации и совокупность клиентов; роль «участник сегмента» экземплярами не моделируется"),
    ("Product", "предметный", "товар или товарная категория", "Product",
     "endurant: kind"),
    ("Channel", "предметный", "канал взаимодействия", "Channel",
     "endurant: kind (канал взаимодействия; в GA4 — категория источника трафика)"),
    ("JEPAFeatureBlock", "аналитический", "блок признаков для JEPA", "JEPA feature block",
     "endurant: kind (информационный объект — блок признаков); sortal для ролей ValidFeature/InvalidFeature"),
]

SUBCLASS_OF = {
    "ValidFeature": ["JEPAFeatureBlock"],
    "InvalidFeature": ["JEPAFeatureBlock"],
}

# name, domain, range, comment (ru), label (ru), label (en)
OBJECT_PROPERTIES = [
    ("hasGoal", "ResearchProject", "ResearchGoal", "проект имеет цель", "имеет цель", "has goal"),
    ("tests", "ResearchProject", "Hypothesis", "проект проверяет гипотезу", "проверяет", "tests"),
    ("materializes", "DataSource", "Dataset", "источник материализуется в набор данных", "материализует", "materializes"),
    ("derivedFrom", "Indicator", "Dataset", "индикатор получен из набора данных", "получен из", "derived from"),
    ("operationalizedBy", "Hypothesis", "Indicator", "гипотеза операционализируется индикатором", "операционализируется", "operationalized by"),
    ("measures", "Indicator", "Factor", "индикатор измеряет фактор", "измеряет", "measures"),
    ("affects", "Factor", "KPI", "фактор влияет на KPI (моделируемая связь, не доказанная причинность)", "влияет на", "affects"),
    ("appliesTo", "Method", "Dataset", "метод применяется к набору данных", "применяется к", "applies to"),
    ("hasGranularity", "Dataset", "TimeGranularity", "набор данных имеет гранулярность", "имеет гранулярность", "has granularity"),
    ("hasMinGranularity", "Method", "TimeGranularity", "метод требует минимальную гранулярность", "требует гранулярность", "has minimal granularity"),
    ("justifies", "Insight", "Decision", "вывод обосновывает решение", "обосновывает", "justifies"),
    ("implements", "Decision", "Action", "решение реализуется действием", "реализуется через", "implements"),
    ("InapplicableMethod", "Method", "Dataset",
     "выводимое правилом 3 отношение неприменимости метода к набору данных; в ABox не утверждается",
     "неприменим к", "inapplicable to"),
    ("producedBy", "Insight", "Method",
     "вывод получен применением метода; индивиды Method обозначают конкретные конфигурации, применённые в проекте",
     "получен методом", "produced by"),
    ("addresses", "Insight", "Hypothesis",
     "вывод относится к гипотезе; не означает её подтверждения", "относится к гипотезе", "addresses"),
    ("evaluatedBy", "Decision", "KPI",
     "выбранный критерий оценки решения; не измеренный эффект", "оценивается по", "evaluated by"),
    ("usedForHorizon", "JEPAFeatureBlock", "ForecastHorizon",
     "блок подготовлен как вход прогноза с данным cutoff; контекст временной проверки", "используется для горизонта", "used for horizon"),
    ("invalidFor", "JEPAFeatureBlock", "ForecastHorizon",
     "выводимое правилом 2 отношение: блок нарушает временную корректность для данного горизонта; в ABox не утверждается",
     "недопустим для горизонта", "invalid for"),
    ("generatesFeatureBlock", "Indicator", "JEPAFeatureBlock",
     "map_JEPA: индикатор порождает блок признаков", "порождает блок признаков", "generates feature block"),
]

# name, domain (or None), xsd range, comment (ru), label (ru), label (en)
DATA_PROPERTIES = [
    ("hasRank", "TimeGranularity", "integer", "ранг гранулярности; меньший ранг — более детальная шкала", "ранг", "rank"),
    ("hasTimeUpperBound", "JEPAFeatureBlock", "dateTime", "верхняя граница закрытого интервала блока, без смещения зоны", "верхняя граница", "time upper bound"),
    ("hasTimeLowerBound", "JEPAFeatureBlock", "dateTime", "нижняя граница закрытого интервала блока, без смещения зоны", "нижняя граница", "time lower bound"),
    ("hasCutoffTime", "ForecastHorizon", "dateTime", "cutoff прогноза; значение блока, равное cutoff, допустимо", "cutoff", "cutoff time"),
    ("hasWindowDays", None, "integer", "число календарных дней, включительно покрываемых закрытым интервалом", "длина окна, дней", "window days"),
    ("hasUnit", None, "string", "единица измерения KPI или индикатора", "единица измерения", "unit"),
    ("hasSourceReference", None, "string",
     "ссылка на источник экземпляра в формате «источник:таблица.поле» либо пометка «синтетический»", "ссылка на источник", "source reference"),
]

ANNOTATION_PROPERTIES = [
    ("hasFCMConcept", "map_NCC: Indicator/Factor/KPI -> FCM concept (несколько сущностей могут отображаться в один концепт)"),
    ("sourceDocument", "source document or requirement reference"),
    ("ufoDistinction", "базовое различение UFO, использованное при проектировании класса; не утверждение о формальном UFO-compliance"),
    ("answersCompetencyQuestion", "идентификатор компетентностного вопроса, в ответе на который участвует сущность"),
    ("hasCompetencyQuestion", "компетентностный вопрос онтологии: идентификатор, формулировка, файл запроса"),
    ("temporalConvention", "договор о представлении времени в графе"),
]

RESTRICTIONS = {
    "ResearchProject": [{"property": "hasGoal", "kind": "minQualifiedCardinality", "value": "1", "on_class": "ResearchGoal"}],
    "Hypothesis": [{"property": "operationalizedBy", "kind": "minQualifiedCardinality", "value": "1", "on_class": "Indicator"}],
    "Indicator": [
        {"property": "derivedFrom", "kind": "someValuesFrom", "on_class": "Dataset"},
        {"property": "measures", "kind": "maxQualifiedCardinality", "value": "1", "on_class": "Factor"},
    ],
    "Factor": [{"property": "affects", "kind": "someValuesFrom", "on_class": "KPI"}],
    "Dataset": [{"property": "hasGranularity", "kind": "qualifiedCardinality", "value": "1", "on_class": "TimeGranularity"}],
    "Method": [{"property": "hasMinGranularity", "kind": "qualifiedCardinality", "value": "1", "on_class": "TimeGranularity"}],
    "KPI": [{"property": "hasUnit", "kind": "someDataValuesFrom", "datatype": "string"}],
    "JEPAFeatureBlock": [{"property": "hasTimeUpperBound", "kind": "qualifiedDataCardinality", "value": "1", "datatype": "dateTime"}],
    "Insight": [
        {"property": "producedBy", "kind": "someValuesFrom", "on_class": "Method"},
        {"property": "addresses", "kind": "someValuesFrom", "on_class": "Hypothesis"},
    ],
    "Decision": [
        {"property": "justifies", "kind": "inverseSomeValuesFrom", "on_class": "Insight"},
        {"property": "implements", "kind": "someValuesFrom", "on_class": "Action"},
        {"property": "evaluatedBy", "kind": "someValuesFrom", "on_class": "KPI"},
    ],
    "Action": [{"property": "implements", "kind": "inverseSomeValuesFrom", "on_class": "Decision"}],
}

# (property, filler class) SubClassOf target class
GENERAL_AXIOMS = [("invalidFor", "ForecastHorizon", "InvalidFeature")]

CQ_TEXTS = [
    ("CQ1", "Какие источники данных используются для проверки гипотезы H?", "rev1_cq1_sources_for_hypothesis.rq"),
    ("CQ2", "Какие факторы связаны с KPI K отношением affects?", "rev1_cq2_factors_for_kpi.rq"),
    ("CQ3", "Какие признаковые блоки нарушают временную корректность и для какого горизонта прогноза?", "rev1_cq3_invalid_feature_blocks.rq"),
    ("CQ4", "Какие методы неприменимы к набору данных D по временной гранулярности?", "rev1_cq4_inapplicable_methods.rq"),
    ("CQ5", "Какая полная цепочка (гипотеза, данные, источники, индикатор, фактор, метод, вывод, действие, KPI) обосновывает решение D?", "rev1_cq5_decision_chain.rq"),
    ("CQ6", "У каких решений цепочка обоснования неполна и какое обязательное ребро отсутствует?", "rev1_cq6_incomplete_decisions.rq"),
    ("CQ7", "Какие блоки, одобренные ручной разметкой, нарушают временную корректность для своего горизонта?", "rev1_cq7_approved_blocks_with_violation.rq"),
    ("CQ8", "Какие признаковые блоки порождены каким индикатором (map_JEPA)?", "rev1_cq8_feature_blocks_by_indicator.rq"),
    ("CQ9", "Есть ли в графе временные литералы со смещением зоны, нарушающие договор о времени?", "rev1_cq9_datetime_literals_with_offset.rq"),
]

CQ_ENTITIES = {
    "CQ1": ["Hypothesis", "Indicator", "Dataset", "DataSource", "operationalizedBy", "derivedFrom", "materializes"],
    "CQ2": ["Factor", "KPI", "affects"],
    "CQ3": ["JEPAFeatureBlock", "ForecastHorizon", "InvalidFeature", "usedForHorizon", "invalidFor", "hasTimeUpperBound", "hasCutoffTime"],
    "CQ4": ["Method", "Dataset", "TimeGranularity", "InapplicableMethod", "appliesTo", "hasGranularity", "hasMinGranularity", "hasRank"],
    "CQ5": ["Decision", "Insight", "Method", "Dataset", "DataSource", "Hypothesis", "Indicator", "Factor", "KPI", "Action",
            "justifies", "producedBy", "addresses", "appliesTo", "materializes", "operationalizedBy", "derivedFrom", "measures", "affects", "evaluatedBy", "implements"],
    "CQ6": ["Decision", "Insight", "justifies", "implements", "evaluatedBy", "producedBy", "addresses", "appliesTo"],
    "CQ7": ["ValidFeature", "InvalidFeature", "invalidFor"],
    "CQ8": ["Indicator", "JEPAFeatureBlock", "generatesFeatureBlock"],
    "CQ9": ["hasTimeUpperBound", "hasTimeLowerBound", "hasCutoffTime"],
}

TEMPORAL_CONVENTION = (
    "Все литералы xsd:dateTime записаны в одной локальной зоне источника без смещения; смешение литералов со "
    "смещением и без него запрещено (частичный порядок XSD). Интервалы блоков закрытые [lower, upper]; "
    "hasWindowDays — число календарных дней включительно. Значение, равное cutoff, допустимо: правило 2 "
    "использует строгое swrlb:greaterThan. Нарушение выводится как invalidFor(block, horizon) только для пар, "
    "связанных usedForHorizon; отсутствие вывода не означает допустимость."
)

DEMO_INDIVIDUALS = {
    "ResearchProject_RetailMarketing_Study": {
        "types": ["ResearchProject"],
        "object": {"hasGoal": ["ResearchGoal_ExplainSalesVolume"], "tests": ["Hypothesis_H1"]},
        "data": {"hasSourceReference": [("демонстрационный кейс по dunnhumby The Complete Journey и GA4 Sample Ecommerce", "string")]},
    },
    "ResearchGoal_ExplainSalesVolume": {"types": ["ResearchGoal"]},
    "Hypothesis_H1": {
        "types": ["Hypothesis"],
        "object": {"operationalizedBy": ["SalesAmount", "CampaignBudget"]},
        "annotations": {"comment": ["H1: промо-активность (уровень бюджета кампании) влияет на объём продаж; операционализирована индикаторами SalesAmount и CampaignBudget"]},
    },
    "Household_1042": {
        "types": ["BuyerPersona"],
        "data": {"hasSourceReference": [("dunnhumby:hh_demographic.household_key", "string")]},
    },
    "Segment_HighIncome": {
        "types": ["CustomerSegment"],
        "data": {"hasSourceReference": [("dunnhumby:hh_demographic.INCOME_DESC", "string")]},
    },
    "Prod_4721": {
        "types": ["Product"],
        "data": {"hasSourceReference": [("dunnhumby:product.PRODUCT_ID", "string")]},
    },
    "Channel_Web": {
        "types": ["Channel"],
        "data": {"hasSourceReference": [("sqlite:ga4_daily_events.source (реализованный путь GA4→SQLite)", "string")]},
    },
    "Camp_TypeB_Jan": {
        "types": ["Campaign"],
        "data": {"hasSourceReference": [("dunnhumby:campaign_desc.CAMPAIGN (DESCRIPTION=TypeB)", "string")]},
        "annotations": {"comment": ["Campaign example from dunnhumby campaign table; used as a marketing contact context for DS_Trans_Daily."]},
    },
    "ERP_Sales_DB": {
        "types": ["DataSource"],
        "object": {"materializes": ["DS_Trans_Daily"]},
        "data": {"hasSourceReference": [("dunnhumby:transaction_data (демонстрационная роль ERP)", "string")]},
    },
    "CRM_Loyalty_DB": {
        "types": ["DataSource"],
        "object": {"materializes": ["DS_Trans_Daily"]},
        "data": {"hasSourceReference": [("dunnhumby:campaign_table, coupon_redempt (демонстрационная роль CRM)", "string")]},
    },
    "DS_Trans_Daily": {
        "types": ["Dataset"],
        "object": {"hasGranularity": ["day"]},
        "data": {"hasSourceReference": [("dunnhumby:transaction_data, агрегат по DAY", "string")]},
    },
    "DS_Survey_Monthly": {
        "types": ["Dataset"],
        "object": {"hasGranularity": ["month"]},
        "data": {"hasSourceReference": [("синтетический: месячный набор для демонстрации правила 3", "string")]},
    },
    "SalesAmount": {
        "types": ["Indicator"],
        "object": {"derivedFrom": ["DS_Trans_Daily"], "generatesFeatureBlock": ["block_d7", "block_w4"]},
        "data": {"hasUnit": [("monetary_value", "string")], "hasSourceReference": [("dunnhumby:transaction_data.SALES_VALUE", "string")]},
    },
    "CouponRedemptionRate": {
        "types": ["Indicator"],
        "object": {"derivedFrom": ["DS_Trans_Daily"], "measures": ["Loyalty"]},
        "data": {"hasUnit": [("ratio", "string")], "hasSourceReference": [("dunnhumby:coupon_redempt / campaign_table (доля погашённых купонов)", "string")]},
    },
    "CampaignBudget": {
        "types": ["Indicator"],
        "object": {"derivedFrom": ["DS_Trans_Daily"], "measures": ["BudgetLevel"], "generatesFeatureBlock": ["block_future_budget"]},
        "data": {"hasUnit": [("monetary_value", "string")],
                 "hasSourceReference": [("синтетический: в словаре Complete Journey нет поля затрат/бюджета кампании", "string")]},
        "annotations": {"hasFCMConcept": ["BudgetLevel"]},
    },
    "CompetitorPrice": {
        "types": ["Indicator"],
        "object": {"derivedFrom": ["DS_Trans_Daily"], "measures": ["PriceAttractiveness"], "generatesFeatureBlock": ["block_c14"]},
        "data": {"hasUnit": [("monetary_value", "string")],
                 "hasSourceReference": [("синтетический: цен конкурентов в источниках нет; в демонстраторе — относительная цена товара к средней по категории", "string")]},
    },
    "BudgetLevel": {"types": ["Factor"], "object": {"affects": ["KPI_SalesVolume", "KPI_Profitability"]}, "annotations": {"hasFCMConcept": ["BudgetLevel"]}},
    "Loyalty": {"types": ["Factor"], "object": {"affects": ["KPI_SalesVolume"]}, "annotations": {"hasFCMConcept": ["Loyalty"]}},
    "PriceAttractiveness": {"types": ["Factor"], "object": {"affects": ["KPI_SalesVolume"]}, "annotations": {"hasFCMConcept": ["PriceAttractiveness"]}},
    "KPI_SalesVolume": {
        "types": ["KPI"],
        "data": {"hasUnit": [("monetary_value", "string")], "hasSourceReference": [("dunnhumby:SUM(transaction_data.SALES_VALUE)", "string")]},
        "annotations": {"hasFCMConcept": ["SalesVolume"]},
    },
    "KPI_Profitability": {
        "types": ["KPI"],
        "data": {"hasUnit": [("ratio", "string")], "hasSourceReference": [("синтетический: себестоимость в источниках отсутствует", "string")]},
        "annotations": {"hasFCMConcept": ["Profitability"]},
    },
    "day": {"types": ["TimeGranularity"], "data": {"hasRank": [("1", "integer")]}},
    "week": {"types": ["TimeGranularity"], "data": {"hasRank": [("2", "integer")]}},
    "month": {"types": ["TimeGranularity"], "data": {"hasRank": [("3", "integer")]}},
    "ForecastHorizon_2021_01_31": {"types": ["ForecastHorizon"], "data": {"hasCutoffTime": [("2021-01-31T23:59:59", "dateTime")]}},
    "block_d7": {
        "types": ["JEPAFeatureBlock", "ValidFeature"],
        "object": {"usedForHorizon": ["ForecastHorizon_2021_01_31"]},
        "data": {"hasTimeLowerBound": [("2021-01-08T00:00:00", "dateTime")], "hasTimeUpperBound": [("2021-01-14T23:59:59", "dateTime")], "hasWindowDays": [("7", "integer")]},
    },
    "block_w4": {
        "types": ["JEPAFeatureBlock", "ValidFeature"],
        "object": {"usedForHorizon": ["ForecastHorizon_2021_01_31"]},
        "data": {"hasTimeLowerBound": [("2021-01-01T00:00:00", "dateTime")], "hasTimeUpperBound": [("2021-01-28T23:59:59", "dateTime")], "hasWindowDays": [("28", "integer")]},
    },
    "block_c14": {
        "types": ["JEPAFeatureBlock", "ValidFeature"],
        "object": {"usedForHorizon": ["ForecastHorizon_2021_01_31"]},
        "data": {"hasTimeLowerBound": [("2021-01-08T00:00:00", "dateTime")], "hasTimeUpperBound": [("2021-01-21T23:59:59", "dateTime")], "hasWindowDays": [("14", "integer")]},
    },
    "block_future_budget": {
        "types": ["JEPAFeatureBlock"],
        "object": {"usedForHorizon": ["ForecastHorizon_2021_01_31"]},
        "data": {"hasTimeLowerBound": [("2021-02-01T00:00:00", "dateTime")], "hasTimeUpperBound": [("2021-02-07T23:59:59", "dateTime")], "hasWindowDays": [("7", "integer")]},
    },
    "FCM_Adaptive": {"types": ["Method"], "object": {"hasMinGranularity": ["week"], "appliesTo": ["DS_Trans_Daily"]}},
    "JEPA_Weekly": {"types": ["Method"], "object": {"hasMinGranularity": ["week"], "appliesTo": ["DS_Trans_Daily", "DS_Survey_Monthly"]}},
    "Insight_PromoSalesImpact": {
        "types": ["Insight"],
        "object": {"justifies": ["Decision_TargetedPromoIncrease"], "producedBy": ["FCM_Adaptive"], "addresses": ["Hypothesis_H1"]},
    },
    "Decision_TargetedPromoIncrease": {
        "types": ["Decision"],
        "object": {"implements": ["Action_RunTargetedCampaign"], "evaluatedBy": ["KPI_SalesVolume"]},
    },
    "Action_RunTargetedCampaign": {"types": ["Action"]},
    # extension individuals of the implemented GA4 -> SQLite path (structure only, no values)
    "GA4_WebEvents_DB": {
        "types": ["DataSource"],
        "object": {"materializes": ["DS_Web_Events"]},
        "data": {"hasSourceReference": [("bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_* → data/processed/ga4_sample.sqlite", "string")]},
    },
    "DS_Web_Events": {
        "types": ["Dataset"],
        "object": {"hasGranularity": ["day"]},
        "data": {"hasSourceReference": [("sqlite:ga4_daily_events (агрегат дневных событий; значения в граф не загружены)", "string")]},
    },
    "Channel_Organic": {
        "types": ["Channel"],
        "data": {"hasSourceReference": [("sqlite:ga4_daily_events.medium = 'organic'", "string")]},
    },
}


def _block(name, upper, horizons, lower=None, extra_types=(), window=None):
    entry = {"types": ["JEPAFeatureBlock", *extra_types], "data": {}}
    if upper is not None:
        entry["data"]["hasTimeUpperBound"] = [(upper, "dateTime")]
    if lower is not None:
        entry["data"]["hasTimeLowerBound"] = [(lower, "dateTime")]
    if window is not None:
        entry["data"]["hasWindowDays"] = [(str(window), "integer")]
    if horizons:
        entry["object"] = {"usedForHorizon": list(horizons)}
    return entry


def _method(name, min_granularity, datasets):
    entry = {"types": ["Method"], "object": {}}
    if min_granularity:
        entry["object"]["hasMinGranularity"] = [min_granularity]
    if datasets:
        entry["object"]["appliesTo"] = list(datasets)
    return entry


CASE_INDIVIDUALS = {
    # temporal cases (contract section 6)
    "H_early": {"types": ["ForecastHorizon"], "data": {"hasCutoffTime": [("2021-01-15T23:59:59", "dateTime")]}},
    "H_late": {"types": ["ForecastHorizon"], "data": {"hasCutoffTime": [("2021-01-31T23:59:59", "dateTime")]}},
    "H_nocutoff": {"types": ["ForecastHorizon"]},
    "blk_before": _block("blk_before", "2021-01-14T23:59:59", ["H_late"], "2021-01-08T00:00:00", window=7),
    "blk_equal": _block("blk_equal", "2021-01-31T23:59:59", ["H_late"], "2021-01-25T00:00:00", window=7),
    "blk_after": _block("blk_after", "2021-02-07T23:59:59", ["H_late"], "2021-02-01T00:00:00", window=7),
    "blk_after_1s": _block("blk_after_1s", "2021-02-01T00:00:00", ["H_late"], "2021-01-25T00:00:00", window=8),
    "blk_no_upper": _block("blk_no_upper", None, ["H_late"], "2021-01-25T00:00:00"),
    "blk_no_horizon": _block("blk_no_horizon", "2021-02-07T23:59:59", [], "2021-02-01T00:00:00", window=7),
    "blk_horizon_nocutoff": _block("blk_horizon_nocutoff", "2021-02-07T23:59:59", ["H_nocutoff"], "2021-02-01T00:00:00", window=7),
    "blk_two_contexts": _block("blk_two_contexts", "2021-01-20T23:59:59", ["H_early", "H_late"], "2021-01-14T00:00:00", window=7),
    "blk_late_only": _block("blk_late_only", "2021-01-20T23:59:59", ["H_late"], "2021-01-14T00:00:00", window=7),
    "blk_approved_leak": _block("blk_approved_leak", "2021-02-07T23:59:59", ["H_late"], "2021-02-01T00:00:00", extra_types=("ValidFeature",), window=7),
    "blk_offset_literal": _block("blk_offset_literal", "2021-02-07T23:59:59+03:00", ["H_late"], "2021-02-01T00:00:00+03:00", window=7),
    # granularity cases
    "g_day": {"types": ["TimeGranularity"], "data": {"hasRank": [("1", "integer")]}},
    "g_week": {"types": ["TimeGranularity"], "data": {"hasRank": [("2", "integer")]}},
    "g_month": {"types": ["TimeGranularity"], "data": {"hasRank": [("3", "integer")]}},
    "g_week2": {"types": ["TimeGranularity"], "data": {"hasRank": [("2", "integer")]}},
    "g_norank": {"types": ["TimeGranularity"]},
    "ds_day": {"types": ["Dataset"], "object": {"hasGranularity": ["g_day"]}},
    "ds_week": {"types": ["Dataset"], "object": {"hasGranularity": ["g_week"]}},
    "ds_month": {"types": ["Dataset"], "object": {"hasGranularity": ["g_month"]}},
    "ds_week2": {"types": ["Dataset"], "object": {"hasGranularity": ["g_week2"]}},
    "ds_norank": {"types": ["Dataset"], "object": {"hasGranularity": ["g_norank"]}},
    "ds_nogran": {"types": ["Dataset"]},
    "m_week_on_day": _method("m_week_on_day", "g_week", ["ds_day"]),
    "m_week_on_week": _method("m_week_on_week", "g_week", ["ds_week"]),
    "m_week_on_month": _method("m_week_on_month", "g_week", ["ds_month"]),
    "m_nomin_on_month": _method("m_nomin_on_month", None, ["ds_month"]),
    "m_week_on_nogran": _method("m_week_on_nogran", "g_week", ["ds_nogran"]),
    "m_week_on_norank": _method("m_week_on_norank", "g_week", ["ds_norank"]),
    "m_week_no_applies": _method("m_week_no_applies", "g_week", []),
    "m_week_two_ds": _method("m_week_two_ds", "g_week", ["ds_day", "ds_month"]),
    "m_week_on_week2": _method("m_week_on_week2", "g_week", ["ds_week2"]),
    "m_month_on_week": _method("m_month_on_week", "g_month", ["ds_week"]),
    # decision chain cases (SPARQL CQ5/CQ6; no reasoning needed)
    "src_case": {"types": ["DataSource"], "object": {"materializes": ["ds_case"]}},
    "ds_case": {"types": ["Dataset"]},
    "hyp_case": {"types": ["Hypothesis"], "object": {"operationalizedBy": ["ind_case"]}},
    "ind_case": {"types": ["Indicator"], "object": {"derivedFrom": ["ds_case"], "measures": ["fac_case"]}},
    "fac_case": {"types": ["Factor"], "object": {"affects": ["kpi_case"]}},
    "kpi_case": {"types": ["KPI"], "data": {"hasUnit": [("monetary_value", "string")]}},
    "act_case": {"types": ["Action"]},
    "m_case": {"types": ["Method"], "object": {"appliesTo": ["ds_case"]}},
    "m_no_dataset": {"types": ["Method"]},
    "ins_full": {"types": ["Insight"], "object": {"justifies": ["dec_full"], "producedBy": ["m_case"], "addresses": ["hyp_case"]}},
    "dec_full": {"types": ["Decision"], "object": {"implements": ["act_case"], "evaluatedBy": ["kpi_case"]}},
    "dec_no_insight": {"types": ["Decision"], "object": {"implements": ["act_case"], "evaluatedBy": ["kpi_case"]}},
    "ins_no_action": {"types": ["Insight"], "object": {"justifies": ["dec_no_action"], "producedBy": ["m_case"], "addresses": ["hyp_case"]}},
    "dec_no_action": {"types": ["Decision"], "object": {"evaluatedBy": ["kpi_case"]}},
    "ins_no_kpi": {"types": ["Insight"], "object": {"justifies": ["dec_no_kpi"], "producedBy": ["m_case"], "addresses": ["hyp_case"]}},
    "dec_no_kpi": {"types": ["Decision"], "object": {"implements": ["act_case"]}},
    "ins_no_method": {"types": ["Insight"], "object": {"justifies": ["dec_no_method"], "addresses": ["hyp_case"]}},
    "dec_no_method": {"types": ["Decision"], "object": {"implements": ["act_case"], "evaluatedBy": ["kpi_case"]}},
    "ins_no_hypothesis": {"types": ["Insight"], "object": {"justifies": ["dec_no_hypothesis"], "producedBy": ["m_case"]}},
    "dec_no_hypothesis": {"types": ["Decision"], "object": {"implements": ["act_case"], "evaluatedBy": ["kpi_case"]}},
    "ins_no_dataset": {"types": ["Insight"], "object": {"justifies": ["dec_no_dataset"], "producedBy": ["m_no_dataset"], "addresses": ["hyp_case"]}},
    "dec_no_dataset": {"types": ["Decision"], "object": {"implements": ["act_case"], "evaluatedBy": ["kpi_case"]}},
    # D08: all local edges present, but the dataset has no materializing source
    "ds_nosource": {"types": ["Dataset"]},
    "m_nosource": {"types": ["Method"], "object": {"appliesTo": ["ds_nosource"]}},
    "ind_nosource": {"types": ["Indicator"], "object": {"derivedFrom": ["ds_nosource"], "measures": ["fac_case"]}},
    "hyp_nosource": {"types": ["Hypothesis"], "object": {"operationalizedBy": ["ind_nosource"]}},
    "ins_no_source": {"types": ["Insight"], "object": {"justifies": ["dec_no_source"], "producedBy": ["m_nosource"], "addresses": ["hyp_nosource"]}},
    "dec_no_source": {"types": ["Decision"], "object": {"implements": ["act_case"], "evaluatedBy": ["kpi_case"]}},
    # D09: method applies to a dataset different from the one the hypothesis indicator is derived from
    "src_other": {"types": ["DataSource"], "object": {"materializes": ["ds_other"]}},
    "ds_other": {"types": ["Dataset"]},
    "m_other": {"types": ["Method"], "object": {"appliesTo": ["ds_other"]}},
    "ins_mismatch_ds": {"types": ["Insight"], "object": {"justifies": ["dec_mismatch_dataset"], "producedBy": ["m_other"], "addresses": ["hyp_case"]}},
    "dec_mismatch_dataset": {"types": ["Decision"], "object": {"implements": ["act_case"], "evaluatedBy": ["kpi_case"]}},
    # D10: decision evaluated by a KPI that the factor of the hypothesis chain does not affect
    "kpi_other": {"types": ["KPI"], "data": {"hasUnit": [("ratio", "string")]}},
    "ins_mismatch_kpi": {"types": ["Insight"], "object": {"justifies": ["dec_mismatch_kpi"], "producedBy": ["m_case"], "addresses": ["hyp_case"]}},
    "dec_mismatch_kpi": {"types": ["Decision"], "object": {"implements": ["act_case"], "evaluatedBy": ["kpi_other"]}},
}

QUERIES = {
    "rev1_cq1_sources_for_hypothesis.rq": """PREFIX : <http://example.org/marketing-research-ontology#>

# CQ1: data sources used to test hypothesis H1
SELECT DISTINCT ?source WHERE {
  :Hypothesis_H1 :operationalizedBy ?indicator .
  ?indicator :derivedFrom ?dataset .
  ?source :materializes ?dataset .
}
ORDER BY ?source
""",
    "rev1_cq2_factors_for_kpi.rq": """PREFIX : <http://example.org/marketing-research-ontology#>

# CQ2: factors linked to KPI_SalesVolume by affects
SELECT ?factor WHERE {
  ?factor a :Factor .
  ?factor :affects :KPI_SalesVolume .
}
ORDER BY ?factor
""",
    "rev1_cq3_invalid_feature_blocks.rq": """PREFIX : <http://example.org/marketing-research-ontology#>

# CQ3: feature blocks violating temporal correctness, with the horizon they violate (rule 2, requires inference)
SELECT ?block ?horizon WHERE {
  ?block :invalidFor ?horizon .
}
ORDER BY ?block ?horizon
""",
    "rev1_cq4_inapplicable_methods.rq": """PREFIX : <http://example.org/marketing-research-ontology#>

# CQ4: method/dataset pairs inferred as inapplicable by granularity (rule 3, requires inference)
SELECT ?method ?dataset WHERE {
  ?method :InapplicableMethod ?dataset .
}
ORDER BY ?method ?dataset
""",
    "rev1_cq5_decision_chain.rq": """PREFIX : <http://example.org/marketing-research-ontology#>

# CQ5: complete justification chain of each decision (asserted graph; see RULE_CONTRACT.md section 5)
SELECT ?decision ?insight ?method ?dataset ?source ?hypothesis ?indicator ?factor ?kpi ?action WHERE {
  ?decision a :Decision ;
            :implements ?action ;
            :evaluatedBy ?kpi .
  ?insight :justifies ?decision ;
           :producedBy ?method ;
           :addresses ?hypothesis .
  ?method :appliesTo ?dataset .
  ?source :materializes ?dataset .
  ?hypothesis :operationalizedBy ?indicator .
  ?indicator :derivedFrom ?dataset ;
             :measures ?factor .
  ?factor :affects ?kpi .
}
ORDER BY ?decision ?source ?indicator
""",
    "rev1_cq6_incomplete_decisions.rq": """PREFIX : <http://example.org/marketing-research-ontology#>

# CQ6: decisions whose justification chain is incomplete (closed-world check by query).
# "completeChain" = no complete consistent chain in the sense of CQ5 exists for the decision
# (authoritative completeness verdict); the other rows are local diagnostics naming a missing edge
# of the decision or of one of its justifying insights.
SELECT DISTINCT ?decision ?missing WHERE {
  { ?decision a :Decision .
    FILTER NOT EXISTS {
      ?decision :implements ?a0 ; :evaluatedBy ?k0 .
      ?i0 :justifies ?decision ; :producedBy ?m0 ; :addresses ?h0 .
      ?m0 :appliesTo ?d0 . ?s0 :materializes ?d0 .
      ?h0 :operationalizedBy ?ind0 . ?ind0 :derivedFrom ?d0 ; :measures ?f0 . ?f0 :affects ?k0 .
    }
    BIND("completeChain" AS ?missing) }
  UNION
  { ?decision a :Decision . FILTER NOT EXISTS { ?i :justifies ?decision } BIND("justifies" AS ?missing) }
  UNION
  { ?decision a :Decision . FILTER NOT EXISTS { ?decision :implements ?a } BIND("implements" AS ?missing) }
  UNION
  { ?decision a :Decision . FILTER NOT EXISTS { ?decision :evaluatedBy ?k } BIND("evaluatedBy" AS ?missing) }
  UNION
  { ?decision a :Decision . ?i2 :justifies ?decision . FILTER NOT EXISTS { ?i2 :producedBy ?m } BIND("producedBy" AS ?missing) }
  UNION
  { ?decision a :Decision . ?i3 :justifies ?decision . FILTER NOT EXISTS { ?i3 :addresses ?h } BIND("addresses" AS ?missing) }
  UNION
  { ?decision a :Decision . ?i4 :justifies ?decision . ?i4 :producedBy ?m2 . FILTER NOT EXISTS { ?m2 :appliesTo ?d } BIND("appliesTo" AS ?missing) }
}
ORDER BY ?decision ?missing
""",
    "rev1_cq7_approved_blocks_with_violation.rq": """PREFIX : <http://example.org/marketing-research-ontology#>

# CQ7: blocks approved by manual labelling (ValidFeature) that nevertheless violate temporal correctness (requires inference)
SELECT ?block ?horizon WHERE {
  ?block a :ValidFeature ;
         :invalidFor ?horizon .
}
ORDER BY ?block ?horizon
""",
    "rev1_cq8_feature_blocks_by_indicator.rq": """PREFIX : <http://example.org/marketing-research-ontology#>

# CQ8: map_JEPA as graph edges: which indicator generates which feature block
SELECT ?indicator ?block WHERE {
  ?indicator :generatesFeatureBlock ?block .
}
ORDER BY ?indicator ?block
""",
    "rev1_cq9_datetime_literals_with_offset.rq": """PREFIX : <http://example.org/marketing-research-ontology#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

# CQ9: temporal convention check: dateTime literals carrying a zone offset are outside the contract
SELECT ?subject ?property ?value WHERE {
  ?subject ?property ?value .
  FILTER(datatype(?value) = xsd:dateTime && REGEX(STR(?value), "(Z|[+-][0-9]{2}:[0-9]{2})$"))
}
ORDER BY ?subject ?property
""",
    "rev1_count_named_classes.rq": """PREFIX owl: <http://www.w3.org/2002/07/owl#>

SELECT (COUNT(DISTINCT ?class) AS ?classCount) WHERE {
  ?class a owl:Class .
  FILTER(isIRI(?class))
  FILTER(STRSTARTS(STR(?class), "http://example.org/marketing-research-ontology#"))
}
""",
}


def iri(name: str) -> str:
    return BASE + name


def xml_text(value: str) -> str:
    return escape(str(value))


def xsd_resource(datatype: str) -> str:
    return XSD + datatype


def datatype_attr(datatype: str) -> str:
    return f'rdf:datatype="{xsd_resource(datatype)}"'


def cq_annotations(name: str) -> list[str]:
    return [f"    <mr:answersCompetencyQuestion>{cq}</mr:answersCompetencyQuestion>"
            for cq, entities in CQ_ENTITIES.items() if name in entities]


def add_restriction(lines: list[str], restriction: dict[str, str], indent: str = "    ") -> None:
    kind = restriction["kind"]
    lines.append(f"{indent}<rdfs:subClassOf>")
    lines.append(f"{indent}  <owl:Restriction>")
    if kind == "inverseSomeValuesFrom":
        lines.append(f"{indent}    <owl:onProperty>")
        lines.append(f'{indent}      <rdf:Description><owl:inverseOf rdf:resource="{iri(restriction["property"])}"/></rdf:Description>')
        lines.append(f"{indent}    </owl:onProperty>")
        lines.append(f'{indent}    <owl:someValuesFrom rdf:resource="{iri(restriction["on_class"])}"/>')
    else:
        lines.append(f'{indent}    <owl:onProperty rdf:resource="{iri(restriction["property"])}"/>')
        if kind == "someValuesFrom":
            lines.append(f'{indent}    <owl:someValuesFrom rdf:resource="{iri(restriction["on_class"])}"/>')
        elif kind == "someDataValuesFrom":
            lines.append(f'{indent}    <owl:someValuesFrom rdf:resource="{xsd_resource(restriction["datatype"])}"/>')
        elif kind in {"minQualifiedCardinality", "maxQualifiedCardinality", "qualifiedCardinality"}:
            lines.append(f'{indent}    <owl:{kind} rdf:datatype="{xsd_resource("nonNegativeInteger")}">{restriction["value"]}</owl:{kind}>')
            lines.append(f'{indent}    <owl:onClass rdf:resource="{iri(restriction["on_class"])}"/>')
        elif kind == "qualifiedDataCardinality":
            lines.append(f'{indent}    <owl:qualifiedCardinality rdf:datatype="{xsd_resource("nonNegativeInteger")}">{restriction["value"]}</owl:qualifiedCardinality>')
            lines.append(f'{indent}    <owl:onDataRange rdf:resource="{xsd_resource(restriction["datatype"])}"/>')
        else:
            raise ValueError(f"Unsupported restriction kind: {kind}")
    lines.append(f"{indent}  </owl:Restriction>")
    lines.append(f"{indent}</rdfs:subClassOf>")


def build_header(ontology_iri: str, version_iri: str, label: str, comment: str) -> list[str]:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<rdf:RDF xml:base="{ontology_iri}"',
        '  xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"',
        '  xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"',
        '  xmlns:owl="http://www.w3.org/2002/07/owl#"',
        '  xmlns:xsd="http://www.w3.org/2001/XMLSchema#"',
        '  xmlns:swrl="http://www.w3.org/2003/11/swrl#"',
        '  xmlns:swrlb="http://www.w3.org/2003/11/swrlb#"',
        f'  xmlns:mr="{BASE}">',
        f'  <owl:Ontology rdf:about="{ontology_iri}">',
        f'    <owl:versionIRI rdf:resource="{version_iri}"/>',
        f"    <rdfs:label>{xml_text(label)}</rdfs:label>",
        f"    <rdfs:comment>{xml_text(comment)}</rdfs:comment>",
        "    <owl:versionInfo>rev1</owl:versionInfo>",
        f"    <mr:temporalConvention>{xml_text(TEMPORAL_CONVENTION)}</mr:temporalConvention>",
    ]
    for cq_id, text, query_file in CQ_TEXTS:
        lines.append(f"    <mr:hasCompetencyQuestion>{xml_text(f'{cq_id}: {text} [queries/{query_file}]')}</mr:hasCompetencyQuestion>")
    lines.append("  </owl:Ontology>")
    lines.append("")
    return lines


def build_tbox(lines: list[str]) -> None:
    for prop, comment in ANNOTATION_PROPERTIES:
        lines.extend([
            f'  <owl:AnnotationProperty rdf:about="{iri(prop)}">',
            f"    <rdfs:comment>{xml_text(comment)}</rdfs:comment>",
            "  </owl:AnnotationProperty>",
            "",
        ])

    for class_name, layer, role, label_en, ufo in CLASSES:
        lines.append(f'  <owl:Class rdf:about="{iri(class_name)}">')
        lines.append(f'    <rdfs:label xml:lang="en">{xml_text(label_en)}</rdfs:label>')
        lines.append(f'    <rdfs:label xml:lang="ru">{xml_text(role)}</rdfs:label>')
        if class_name == "JEPAFeatureBlock":
            lines.append("    <rdfs:label>FeatureBlock</rdfs:label>")
        lines.append(f"    <rdfs:comment>{xml_text(layer)} layer: {xml_text(role)}.</rdfs:comment>")
        lines.append(f"    <mr:ufoDistinction>{xml_text(ufo)}</mr:ufoDistinction>")
        lines.extend(cq_annotations(class_name))
        lines.append("    <mr:sourceDocument>docs/revision/RULE_CONTRACT.md</mr:sourceDocument>")
        for parent in SUBCLASS_OF.get(class_name, []):
            lines.append(f'    <rdfs:subClassOf rdf:resource="{iri(parent)}"/>')
        for restriction in RESTRICTIONS.get(class_name, []):
            add_restriction(lines, restriction)
        lines.append("  </owl:Class>")
        lines.append("")

    for prop, filler, target in GENERAL_AXIOMS:
        lines.extend([
            "  <!-- general class axiom: (prop some filler) SubClassOf target -->",
            "  <owl:Restriction>",
            f'    <owl:onProperty rdf:resource="{iri(prop)}"/>',
            f'    <owl:someValuesFrom rdf:resource="{iri(filler)}"/>',
            f'    <rdfs:subClassOf rdf:resource="{iri(target)}"/>',
            "  </owl:Restriction>",
            "",
        ])

    for prop, domain, range_, comment, label_ru, label_en in OBJECT_PROPERTIES:
        lines.append(f'  <owl:ObjectProperty rdf:about="{iri(prop)}">')
        lines.append(f'    <rdfs:label xml:lang="en">{xml_text(label_en)}</rdfs:label>')
        lines.append(f'    <rdfs:label xml:lang="ru">{xml_text(label_ru)}</rdfs:label>')
        lines.append(f"    <rdfs:comment>{xml_text(comment)}.</rdfs:comment>")
        lines.append(f'    <rdfs:domain rdf:resource="{iri(domain)}"/>')
        lines.append(f'    <rdfs:range rdf:resource="{iri(range_)}"/>')
        lines.extend(cq_annotations(prop))
        lines.append("    <mr:sourceDocument>docs/revision/RULE_CONTRACT.md</mr:sourceDocument>")
        lines.append("  </owl:ObjectProperty>")
        lines.append("")

    for prop, domain, range_, comment, label_ru, label_en in DATA_PROPERTIES:
        lines.append(f'  <owl:DatatypeProperty rdf:about="{iri(prop)}">')
        lines.append(f'    <rdfs:label xml:lang="en">{xml_text(label_en)}</rdfs:label>')
        lines.append(f'    <rdfs:label xml:lang="ru">{xml_text(label_ru)}</rdfs:label>')
        lines.append(f"    <rdfs:comment>{xml_text(comment)}.</rdfs:comment>")
        if domain:
            lines.append(f'    <rdfs:domain rdf:resource="{iri(domain)}"/>')
        lines.append(f'    <rdfs:range rdf:resource="{xsd_resource(range_)}"/>')
        lines.extend(cq_annotations(prop))
        lines.append("    <mr:sourceDocument>docs/revision/RULE_CONTRACT.md</mr:sourceDocument>")
        lines.append("  </owl:DatatypeProperty>")
        lines.append("")


def build_abox(lines: list[str], individuals: dict, source_note: str) -> None:
    for individual, config in individuals.items():
        lines.append(f'  <owl:NamedIndividual rdf:about="{iri(individual)}">')
        lines.append(f"    <rdfs:label>{xml_text(individual)}</rdfs:label>")
        lines.append(f"    <mr:sourceDocument>{xml_text(source_note)}</mr:sourceDocument>")
        for class_name in config["types"]:
            lines.append(f'    <rdf:type rdf:resource="{iri(class_name)}"/>')
        for prop, targets in config.get("object", {}).items():
            for target in targets:
                lines.append(f'    <mr:{prop} rdf:resource="{iri(target)}"/>')
        for prop, values in config.get("data", {}).items():
            for value, datatype in values:
                lines.append(f"    <mr:{prop} {datatype_attr(datatype)}>{xml_text(value)}</mr:{prop}>")
        for prop, values in config.get("annotations", {}).items():
            element = "rdfs:comment" if prop == "comment" else f"mr:{prop}"
            for value in values:
                lines.append(f"    <{element}>{xml_text(value)}</{element}>")
        lines.append("  </owl:NamedIndividual>")
        lines.append("")


def add_swrl_rules(lines: list[str]) -> None:
    lines.extend([
        f'  <swrl:Imp rdf:about="{iri("Rule2_InvalidFeatureForHorizon")}">',
        "    <rdfs:label>Rule 2 (rev1): temporal correctness in the context of a forecast horizon</rdfs:label>",
        "    <rdfs:comment>Rule 2 (rev1): JEPAFeatureBlock(?b) ^ usedForHorizon(?b, ?h) ^ hasTimeUpperBound(?b, ?t1) ^ ForecastHorizon(?h) ^ hasCutoffTime(?h, ?t2) ^ swrlb:greaterThan(?t1, ?t2) -&gt; invalidFor(?b, ?h)</rdfs:comment>",
        '    <swrl:body rdf:parseType="Collection">',
        class_atom("JEPAFeatureBlock", "b", 6),
        object_atom("usedForHorizon", "b", "h", 6),
        data_atom("hasTimeUpperBound", "b", "t1", 6),
        class_atom("ForecastHorizon", "h", 6),
        data_atom("hasCutoffTime", "h", "t2", 6),
        builtin_atom("greaterThan", ["t1", "t2"], 6),
        "    </swrl:body>",
        '    <swrl:head rdf:parseType="Collection">',
        object_atom("invalidFor", "b", "h", 6),
        "    </swrl:head>",
        "  </swrl:Imp>",
        "",
        f'  <swrl:Imp rdf:about="{iri("Rule3_InapplicableMethodByGranularity")}">',
        "    <rdfs:label>Rule 3: inapplicable method by granularity</rdfs:label>",
        "    <rdfs:comment>Rule 3: Method(?m) ^ appliesTo(?m, ?d) ^ hasMinGranularity(?m, ?g_min) ^ Dataset(?d) ^ hasGranularity(?d, ?g_data) ^ TimeGranularity(?g_min) ^ TimeGranularity(?g_data) ^ hasRank(?g_min, ?rank_min) ^ hasRank(?g_data, ?rank_data) ^ swrlb:greaterThan(?rank_data, ?rank_min) -&gt; InapplicableMethod(?m, ?d)</rdfs:comment>",
        '    <swrl:body rdf:parseType="Collection">',
        class_atom("Method", "m", 6),
        object_atom("appliesTo", "m", "d", 6),
        object_atom("hasMinGranularity", "m", "g_min", 6),
        class_atom("Dataset", "d", 6),
        object_atom("hasGranularity", "d", "g_data", 6),
        class_atom("TimeGranularity", "g_min", 6),
        class_atom("TimeGranularity", "g_data", 6),
        data_atom("hasRank", "g_min", "rank_min", 6),
        data_atom("hasRank", "g_data", "rank_data", 6),
        builtin_atom("greaterThan", ["rank_data", "rank_min"], 6),
        "    </swrl:body>",
        '    <swrl:head rdf:parseType="Collection">',
        object_atom("InapplicableMethod", "m", "d", 6),
        "    </swrl:head>",
        "  </swrl:Imp>",
        "",
    ])


def var(name: str) -> str:
    return VAR + name


def variable_argument(tag: str, name: str, spaces: int) -> str:
    indent = " " * spaces
    return "\n".join([f"{indent}<swrl:{tag}>", f'{indent}  <swrl:Variable rdf:about="{var(name)}"/>', f"{indent}</swrl:{tag}>"])


def class_atom(class_name: str, arg: str, spaces: int) -> str:
    indent = " " * spaces
    return "\n".join([
        f"{indent}<swrl:ClassAtom>",
        f'{indent}  <swrl:classPredicate rdf:resource="{iri(class_name)}"/>',
        variable_argument("argument1", arg, spaces + 2),
        f"{indent}</swrl:ClassAtom>",
    ])


def object_atom(prop: str, arg1: str, arg2: str, spaces: int) -> str:
    indent = " " * spaces
    return "\n".join([
        f"{indent}<swrl:IndividualPropertyAtom>",
        f'{indent}  <swrl:propertyPredicate rdf:resource="{iri(prop)}"/>',
        variable_argument("argument1", arg1, spaces + 2),
        variable_argument("argument2", arg2, spaces + 2),
        f"{indent}</swrl:IndividualPropertyAtom>",
    ])


def data_atom(prop: str, arg1: str, arg2: str, spaces: int) -> str:
    indent = " " * spaces
    return "\n".join([
        f"{indent}<swrl:DatavaluedPropertyAtom>",
        f'{indent}  <swrl:propertyPredicate rdf:resource="{iri(prop)}"/>',
        variable_argument("argument1", arg1, spaces + 2),
        variable_argument("argument2", arg2, spaces + 2),
        f"{indent}</swrl:DatavaluedPropertyAtom>",
    ])


def builtin_atom(name: str, args: list[str], spaces: int) -> str:
    indent = " " * spaces
    arg_lines = "\n".join(f'{indent}      <swrl:Variable rdf:about="{var(arg)}"/>' for arg in args)
    return "\n".join([
        f"{indent}<swrl:BuiltinAtom>",
        f'{indent}  <swrl:builtin rdf:resource="http://www.w3.org/2003/11/swrlb#{name}"/>',
        f'{indent}  <swrl:arguments rdf:parseType="Collection">',
        arg_lines,
        f"{indent}  </swrl:arguments>",
        f"{indent}</swrl:BuiltinAtom>",
    ])


def build_owl(individuals: dict, ontology_iri: str, version_iri: str, label: str, comment: str, source_note: str) -> str:
    lines = build_header(ontology_iri, version_iri, label, comment)
    build_tbox(lines)
    build_abox(lines, individuals, source_note)
    add_swrl_rules(lines)
    lines.append("</rdf:RDF>")
    lines.append("")
    return "\n".join(lines)


def build_notes() -> str:
    return f"""# Notes: marketing_research_ontology_rev1.owl

Revision 1 of the marketing research ontology: the minimal technical answer to the scientific review.
Generated by `ontology/scripts/generate_marketing_research_ontology_rev1.py`; semantics in `docs/revision/RULE_CONTRACT.md`.
The historical MVP-23 (`marketing_research_ontology_23.owl`) and its tests are unchanged.

- Ontology IRI `{ONTOLOGY_IRI}`, version IRI `{VERSION_IRI}`.
- {len(CLASSES)} named classes (unchanged set), {len(OBJECT_PROPERTIES)} object properties, {len(DATA_PROPERTIES)} data properties, {len(ANNOTATION_PROPERTIES)} annotation properties, {len(DEMO_INDIVIDUALS)} demonstrator individuals.
- New object properties: producedBy, addresses, evaluatedBy, usedForHorizon, invalidFor (inferred), generatesFeatureBlock (was an annotation).
- New data property: hasSourceReference. Removed axiom: ValidFeature disjointWith InvalidFeature (conflicts are reported by CQ7 instead of inconsistency).
- Rule 2 (rev1) infers invalidFor(block, horizon) only for pairs linked by usedForHorizon; InvalidFeature follows by the OWL axiom (invalidFor some ForecastHorizon) SubClassOf InvalidFeature. Rule 3 is unchanged.
- Inferred facts (invalidFor, InvalidFeature, InapplicableMethod) are never asserted in the generated ABox.
- Companion file `marketing_research_ontology_rev1_cases.owl` carries the same TBox and rules with labelled boundary cases only ({len(CASE_INDIVIDUALS)} individuals); expected outcomes: `ontology/cases/expected_outcomes.json`.
- Queries: `queries/rev1_cq1..cq9` and `queries/rev1_count_named_classes.rq`; run with `ontology/scripts/run_cq_queries.py` on the asserted graph plus the inferred axioms exported by `ontology/scripts/run_pellet_check.py`.
"""


def write_outputs() -> None:
    ONTOLOGY_PATH.write_text(build_owl(
        DEMO_INDIVIDUALS, ONTOLOGY_IRI, VERSION_IRI, "Marketing Research Ontology rev1",
        "Revision 1: minimal answer to the scientific review; see docs/revision/RULE_CONTRACT.md.",
        "docs/revision/RULE_CONTRACT.md; demonstrator individuals",
    ), encoding="utf-8")
    CASES_PATH.write_text(build_owl(
        CASE_INDIVIDUALS, CASES_IRI, CASES_IRI + "/rev1", "Marketing Research Ontology rev1 - labelled boundary cases",
        "Same TBox and rules as rev1; ABox contains only labelled boundary cases (docs/revision/RULE_CONTRACT.md section 6).",
        "docs/revision/RULE_CONTRACT.md section 6; labelled case",
    ), encoding="utf-8")
    NOTES_PATH.write_text(build_notes(), encoding="utf-8")
    QUERIES_DIR.mkdir(parents=True, exist_ok=True)
    for filename, query in QUERIES.items():
        (QUERIES_DIR / filename).write_text(query, encoding="utf-8")


def main() -> None:
    write_outputs()
    print(f"Generated {ONTOLOGY_PATH}")
    print(f"Generated {CASES_PATH}")
    print(f"Generated {NOTES_PATH}")
    print(f"Generated {len(QUERIES)} SPARQL queries in {QUERIES_DIR}")


if __name__ == "__main__":
    main()
