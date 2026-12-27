# Реестр компетентностных вопросов rev1

Каждый вопрос связан с файлом запроса, сущностями онтологии (аннотация `answersCompetencyQuestion`), признаком необходимости вывода и ожидаемым ответом на демонстрационном графе rev1. Ожидаемые ответы проверены 2026-09-06 запуском `ontology/scripts/run_cq_queries.py` на объединении asserted-графа `ontology/marketing_research_ontology_rev1.owl` и inferred-графа `ontology/results/rev1_demo/inferred.owl` (Pellet, см. `ontology/results/rev1_demo/pellet.log`); результат — `ontology/results/rev1_demo/cq_results.json`. Тексты вопросов также записаны в заголовке онтологии (`hasCompetencyQuestion`). Автоматическая генерация SPARQL из аннотаций не выполняется и не заявляется: аннотации связывают элементы схемы с вопросами, а запросы хранятся как проверяемые шаблоны.

| ID | Вопрос | Файл запроса | Нужен вывод | Правило / аксиома | Ответ на демонстрационном графе rev1 |
| --- | --- | --- | --- | --- | --- |
| CQ1 | Какие источники данных используются для проверки гипотезы H1? | `queries/rev1_cq1_sources_for_hypothesis.rq` | нет | путь operationalizedBy → derivedFrom → materializes | CRM_Loyalty_DB, ERP_Sales_DB |
| CQ2 | Какие факторы связаны с KPI «Объём продаж» отношением affects? | `queries/rev1_cq2_factors_for_kpi.rq` | нет | affects | BudgetLevel, Loyalty, PriceAttractiveness |
| CQ3 | Какие признаковые блоки нарушают временную корректность и для какого горизонта? | `queries/rev1_cq3_invalid_feature_blocks.rq` | да | правило 2 (rev1) → invalidFor | (block_future_budget, ForecastHorizon_2021_01_31) |
| CQ4 | Какие методы неприменимы к набору данных по гранулярности? | `queries/rev1_cq4_inapplicable_methods.rq` | да | правило 3 → InapplicableMethod | (JEPA_Weekly, DS_Survey_Monthly) |
| CQ5 | Какая полная цепочка обосновывает решение? | `queries/rev1_cq5_decision_chain.rq` | нет | контракт цепочки, раздел 5 RULE_CONTRACT | Decision_TargetedPromoIncrease ← Insight_PromoSalesImpact ← FCM_Adaptive → DS_Trans_Daily ← {CRM_Loyalty_DB, ERP_Sales_DB}; H1 → CampaignBudget → BudgetLevel → KPI_SalesVolume; действие Action_RunTargetedCampaign (2 строки по числу источников) |
| CQ6 | У каких решений цепочка неполна и какое ребро отсутствует? | `queries/rev1_cq6_incomplete_decisions.rq` | нет | замкнутая проверка запросом (NOT EXISTS): диагноз `completeChain` — нет ни одной полной цепочки в смысле CQ5; остальные диагнозы — локальные рёбра | пусто; на файле случаев — D02–D07 с `completeChain` и именем ребра, D08–D10 только `completeChain` |
| CQ7 | Какие одобренные вручную блоки нарушают временную корректность? | `queries/rev1_cq7_approved_blocks_with_violation.rq` | да | ValidFeature ∧ invalidFor | пусто; на файле случаев — (blk_approved_leak, H_late) |
| CQ8 | Какие блоки порождены каким индикатором (map_JEPA)? | `queries/rev1_cq8_feature_blocks_by_indicator.rq` | нет | generatesFeatureBlock | CampaignBudget→block_future_budget; CompetitorPrice→block_c14; SalesAmount→block_d7, block_w4 |
| CQ9 | Есть ли временные литералы со смещением зоны (нарушение договора о времени)? | `queries/rev1_cq9_datetime_literals_with_offset.rq` | нет | договор о времени; проверяется только лексическая форма (смещение или `Z`), не происхождение зоны | пусто; на файле случаев — blk_offset_literal |

## Согласование с таблицей 1 статьи

| Таблица 1 (исходная) | Расхождение | Формулировка rev1 |
| --- | --- | --- |
| CQ1 «Какие источники данных подтверждают гипотезу H?» | «подтверждают» приписывает источнику доказательную силу | «используются для проверки гипотезы H» |
| CQ2 «Какие KPI соотносятся с фактором F?» | направление обратно запросу §5.2 (факторы для KPI) | «Какие факторы связаны с KPI K отношением affects?» |
| CQ3 «Какие признаки нарушают правило временной корректности?» | без контекста горизонта | «…и для какого горизонта прогноза?» |
| CQ4 «Какие методы применимы или неприменимы к набору данных D?» | запрос возвращает только неприменимые; «применим» при открытом мире не выводится | «Какие методы неприменимы к набору данных D по временной гранулярности?» |
| — | отсутствовали вопросы о полноте цепочки, конфликте разметки, отображении и договоре о времени | CQ5–CQ9 |
