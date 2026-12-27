# Оценка размеченных случаев по логу Pellet

Движок: {'reasonerName': 'Pellet 2.3.0', 'pelletVersion': '2.3.0', 'owlapiVersion': '4.5.25.2023-02-15T19:15:49Z', 'javaVersion': '21.0.11 (Eclipse Adoptium)', 'consistent': 'true', 'inputSha256': '0d053e7aee83f9865ceb9fbea5a1050a2cc1bda4637b8c914f3e26c1c8da6f35', 'result': 'OK'}

Привязка доказательств: SHA файла случаев 0d053e7aee83… совпадает с inputSha256 лога и run.json; SHA лога и inferred.owl совпадают с записанными в run.json того же прогона; выводимые факты лога и графа совпадают; result=OK; consistent=true.

| ID | Случай | Статус | Ожидание | Наблюдение | Итог |
| --- | --- | --- | --- | --- | --- |
| T01 | blk_before / H_late | evaluated | invalidFor=False, InvalidFeature=False | invalidFor=False (все горизонты: []), InvalidFeature=False | TN |
| T02 | blk_equal / H_late | evaluated | invalidFor=False, InvalidFeature=False | invalidFor=False (все горизонты: []), InvalidFeature=False | TN |
| T03 | blk_after / H_late | evaluated | invalidFor=True, InvalidFeature=True | invalidFor=True (все горизонты: ['H_late']), InvalidFeature=True | TP |
| T04 | blk_after_1s / H_late | evaluated | invalidFor=True, InvalidFeature=True | invalidFor=True (все горизонты: ['H_late']), InvalidFeature=True | TP |
| T05 | blk_no_upper / H_late | insufficient_data | invalidFor=False, InvalidFeature=False | invalidFor=False (все горизонты: []), InvalidFeature=False | no_false_inference |
| T06 | blk_no_horizon / None | out_of_context | invalidFor=False, InvalidFeature=False | invalidFor=False (все горизонты: []), InvalidFeature=False | no_false_inference |
| T07 | blk_horizon_nocutoff / H_nocutoff | insufficient_data | invalidFor=False, InvalidFeature=False | invalidFor=False (все горизонты: []), InvalidFeature=False | no_false_inference |
| T08a | blk_two_contexts / H_early | evaluated | invalidFor=True, InvalidFeature=True | invalidFor=True (все горизонты: ['H_early']), InvalidFeature=True | TP |
| T08b | blk_two_contexts / H_late | evaluated | invalidFor=False, InvalidFeature=True | invalidFor=False (все горизонты: ['H_early']), InvalidFeature=True | TN |
| T09 | blk_late_only / H_late | evaluated | invalidFor=False, InvalidFeature=False | invalidFor=False (все горизонты: []), InvalidFeature=False | TN |
| T10 | blk_approved_leak / H_late | evaluated | invalidFor=True, InvalidFeature=True | invalidFor=True (все горизонты: ['H_late']), InvalidFeature=True | TP |
| T11 | blk_offset_literal / H_late | out_of_contract | invalidFor=None, InvalidFeature=None | invalidFor=True (все горизонты: ['H_late']), InvalidFeature=True | observation_only |
| G01 | m_week_on_day / ds_day | evaluated | inapplicable=False | inapplicable=False (все наборы: []) | TN |
| G02 | m_week_on_week / ds_week | evaluated | inapplicable=False | inapplicable=False (все наборы: []) | TN |
| G03 | m_week_on_month / ds_month | evaluated | inapplicable=True | inapplicable=True (все наборы: ['ds_month']) | TP |
| G04 | m_nomin_on_month / ds_month | insufficient_data | inapplicable=False | inapplicable=False (все наборы: []) | no_false_inference |
| G05 | m_week_on_nogran / ds_nogran | insufficient_data | inapplicable=False | inapplicable=False (все наборы: []) | no_false_inference |
| G06 | m_week_on_norank / ds_norank | insufficient_data | inapplicable=False | inapplicable=False (все наборы: []) | no_false_inference |
| G07 | m_week_no_applies / ds_month | out_of_context | inapplicable=False | inapplicable=False (все наборы: []) | no_false_inference |
| G08a | m_week_two_ds / ds_day | evaluated | inapplicable=False | inapplicable=False (все наборы: ['ds_month']) | TN |
| G08b | m_week_two_ds / ds_month | evaluated | inapplicable=True | inapplicable=True (все наборы: ['ds_month']) | TP |
| G09 | m_week_on_week2 / ds_week2 | evaluated | inapplicable=False | inapplicable=False (все наборы: []) | TN |
| G10 | m_month_on_week / ds_week | evaluated | inapplicable=False | inapplicable=False (все наборы: []) | TN |
| D01 | dec_full (None) | SPARQL | CQ5 строк=1, CQ6=[] | CQ5 строк=1, CQ6=[] | ok |
| D02 | dec_no_insight (justifies) | SPARQL | CQ5 строк=0, CQ6=['completeChain', 'justifies'] | CQ5 строк=0, CQ6=['completeChain', 'justifies'] | ok |
| D03 | dec_no_action (implements) | SPARQL | CQ5 строк=0, CQ6=['completeChain', 'implements'] | CQ5 строк=0, CQ6=['completeChain', 'implements'] | ok |
| D04 | dec_no_kpi (evaluatedBy) | SPARQL | CQ5 строк=0, CQ6=['completeChain', 'evaluatedBy'] | CQ5 строк=0, CQ6=['completeChain', 'evaluatedBy'] | ok |
| D05 | dec_no_method (producedBy) | SPARQL | CQ5 строк=0, CQ6=['completeChain', 'producedBy'] | CQ5 строк=0, CQ6=['completeChain', 'producedBy'] | ok |
| D06 | dec_no_hypothesis (addresses) | SPARQL | CQ5 строк=0, CQ6=['addresses', 'completeChain'] | CQ5 строк=0, CQ6=['addresses', 'completeChain'] | ok |
| D07 | dec_no_dataset (appliesTo) | SPARQL | CQ5 строк=0, CQ6=['appliesTo', 'completeChain'] | CQ5 строк=0, CQ6=['appliesTo', 'completeChain'] | ok |
| D08 | dec_no_source (materializes (dataset of the chain has no source)) | SPARQL | CQ5 строк=0, CQ6=['completeChain'] | CQ5 строк=0, CQ6=['completeChain'] | ok |
| D09 | dec_mismatch_dataset (none; method dataset differs from the indicator dataset) | SPARQL | CQ5 строк=0, CQ6=['completeChain'] | CQ5 строк=0, CQ6=['completeChain'] | ok |
| D10 | dec_mismatch_kpi (none; decision KPI differs from the KPI affected by the factor) | SPARQL | CQ5 строк=0, CQ6=['completeChain'] | CQ5 строк=0, CQ6=['completeChain'] | ok |

## Итоги

- Правило 2 (пары блок–горизонт, оценённые): TP=4, FP=0, FN=0, TN=4; precision=1.0, recall=1.0; не оценённых/вне контекста: 3, ложных выводов среди них: 0.
- Правило 3 (пары метод–набор, оценённые): TP=2, FP=0, FN=0, TN=5; precision=1.0, recall=1.0; не оценённых/вне контекста: 4, ложных выводов среди них: 0.
- Цепочки решений D01–D10 по CQ5/CQ6: все совпали.
- Полные множества выведенных пар (кроме T11): лишних invalidFor=[], лишних InvalidFeature=[], лишних InapplicableMethod=[] → нарушений контекста нет.
- T10: онтология непротиворечива = True; конфликт разметки возвращён CQ7 = True. T11: литерал со смещением обнаружен CQ9 = True; наблюдение движка: invalidFor=['H_late'] (в метрики не входит).
- Выводимые предикаты во входном ABox: {'invalidFor': 0, 'InapplicableMethod': 0, 'InvalidFeature_types': 0} → ok.
- Общий итог: все оценённые случаи совпали с контрактом.
