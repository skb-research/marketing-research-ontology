# Онтология процесса маркетинговых исследований (Marketing Research Ontology)

Онтология OWL 2 DL с правилами SWRL, формализующая трассируемую цепочку «цель исследования → гипотеза → индикатор → фактор → KPI → решение» и два ограничения согласованности: временную корректность признаковых блоков относительно горизонта прогноза и применимость методов по гранулярности данных.

Материалы сопровождают статью А.С. Сизова, Ю.А. Халина и А.А. Белых «Онтологическая модель процесса маркетинговых исследований для формализации трассируемой цепочки от гипотезы к ключевым показателям эффективности» (журнал «Онтология проектирования»). Выходные данные статьи уточняются.

IRI онтологии: `http://example.org/marketing-research-ontology`, версия `…/rev1`.

## Состав

| Путь | Содержание |
| --- | --- |
| `ontology/marketing_research_ontology_rev1.owl` | Онтология rev1 (RDF/XML): 23 класса, 19 объектных свойств, 7 свойств данных, 37 демонстрационных экземпляров, 2 правила SWRL |
| `ontology/marketing_research_ontology_rev1_cases.owl` | Файл размеченных граничных случаев (71 экземпляр: T01–T11, G01–G10, D01–D10) |
| `ontology/marketing_research_ontology_rev1_notes.md` | Сводка по файлу rev1 |
| `ontology/marketing_research_ontology_23.owl`, `..._23_notes.md` | Предыдущая демонстрационная версия (сохранена для сопоставления) |
| `ontology/cases/expected_outcomes.json` | Ожидаемые исходы для размеченных случаев |
| `ontology/cases/mvp23_two_horizons.owl` | Контрольный файл для сравнения с предыдущей версией (два горизонта прогноза) |
| `ontology/scripts/generate_marketing_research_ontology_rev1.py` | Генератор обоих OWL-файлов rev1 из единого описания |
| `ontology/scripts/run_pellet_check.py`, `RunPelletCheck.java` | Запуск средства вывода Pellet без графического интерфейса, протокол с контрольными суммами |
| `ontology/scripts/run_cq_queries.py` | Выполнение компетентностных запросов над выведенным графом |
| `ontology/scripts/evaluate_cases.py` | Оценка срабатывания правил на размеченных случаях (TP/FP/FN/TN) |
| `ontology/scripts/scale_series.py` | Серия синтетических графов для оценки времени вывода |
| `ontology/scripts/make_mvp23_two_horizons.py` | Построение контрольного файла предыдущей версии |
| `ontology/results/` | Протоколы средства вывода, выведенные графы, результаты запросов, оценка случаев, серия масштабирования |
| `queries/rev1_cq1…cq9.rq`, `rev1_count_named_classes.rq` | Запросы SPARQL для компетентностных вопросов КВ1–КВ9 |
| `docs/revision/RULE_CONTRACT.md` | Контракт правил и ограничений (семантика, граничные случаи) |
| `docs/revision/COMPETENCY_QUESTIONS.md` | Реестр компетентностных вопросов |
| `tests/test_ontology_rev1_contract.py` | Контрактный тест: структура файлов, привязка протоколов по SHA-256, воспроизводимость серии |
| `RELEASE_MANIFEST.json` | Перечень файлов набора с контрольными суммами SHA-256 |

## Как проверить сохранённые результаты

Выполните команды из корня комплекта в окружении Python 3.12. Для повторения девяти запросов SPARQL достаточно сохранённого графа вывода. Устанавливать Pellet для этой проверки не требуется.

Перед запуском тестов сверьте файлы с манифестом первой командой. Если контрольная сумма не совпадает, остановитесь и распакуйте исходный комплект заново.

```bash
python -c "import hashlib, json, pathlib, sys; p=pathlib.Path; m=json.loads(p('RELEASE_MANIFEST.json').read_bytes()); f=m['files']; bad=[k for k,h in f.items() if not p(k).is_file() or hashlib.sha256(p(k).read_bytes()).hexdigest()!=h]; sys.exit(0 if len(f)==m['fileCount']==66 and not bad else 'Check failed: '+str(bad))"
python -m pip install -r requirements-ontology.txt
python -m unittest tests/test_ontology_rev1_contract.py
python ontology/scripts/run_cq_queries.py --ontology ontology/marketing_research_ontology_rev1.owl --inferred ontology/results/rev1_demo/inferred.owl --compare-asserted --out temp/cq_repeat.json
python -c "import json, pathlib, sys; read=lambda p: json.loads(pathlib.Path(p).read_bytes())['queries']; q=read('temp/cq_repeat.json'); sys.exit(0 if len(q)==9 and q==read('ontology/results/rev1_demo/cq_results.json') else 'CQ mismatch')"
```

Ожидаются 20 успешных тестов. Результаты нового запуска записываются в `temp/cq_repeat.json`. Последняя команда сравнивает все девять записей с эталоном, включая ответы до и после логического вывода. При совпадении команда завершается без вывода с кодом 0.

## Как повторить логический вывод

Работайте **в отдельной копии** с теми же зависимостями. Следующие команды перезаписывают исходные OWL, протоколы и отчёты. В Windows для пересборки выберите каталог без кириллицы в пути, чтобы избежать ошибок кодировки при запуске Java. Установите JDK 21 и Protégé 5.6.1 с плагином Pellet. Если Protégé находится вне стандартного каталога Windows, добавьте к обоим вызовам `run_pellet_check.py` параметр `--protege` с путём к каталогу установки.

```bash
python ontology/scripts/generate_marketing_research_ontology_rev1.py
python ontology/scripts/run_pellet_check.py ontology/marketing_research_ontology_rev1.owl --name rev1_demo
python ontology/scripts/run_cq_queries.py --ontology ontology/marketing_research_ontology_rev1.owl --inferred ontology/results/rev1_demo/inferred.owl --compare-asserted --out ontology/results/rev1_demo/cq_results.json
python ontology/scripts/run_pellet_check.py ontology/marketing_research_ontology_rev1_cases.owl --name rev1_cases
python ontology/scripts/evaluate_cases.py
python ontology/scripts/scale_series.py --verify-inputs
python -m unittest tests/test_ontology_rev1_contract.py
```

Команда `--verify-inputs` проверяет входы серии масштабирования без повторного измерения времени.

## Протоколы и контрольные суммы

Контрольные суммы в `RELEASE_MANIFEST.json` относятся к файлам в исходном комплекте. В нём есть файлы с разными окончаниями строк. Правило в `.gitattributes` сохраняет исходные байты при получении файлов через Git. После пересборки контрольные суммы новых протоколов могут отличаться.

Протоколы в `ontology/results/` получены на машине авторов. Для публикации абсолютные пути в файлах заменены обозначениями `<project>`, `<protege>`, `<home>` и `<jdk>`. Из документации и комментариев убраны внутренние номера замечаний. Контрольные суммы связанных файлов пересчитаны. Результаты логического вывода, ответы на запросы, разметка случаев и измерения сохранены. Изменённые файлы и их контрольные суммы перечислены в разделе `redaction` файла `RELEASE_MANIFEST.json`.

## Лицензия

Материалы распространяются по лицензии Creative Commons Attribution 4.0 International (CC BY 4.0), текст — в файле `LICENSE`. При использовании укажите авторов и ссылку на статью.

## Цитирование

Sizov A.S., Khalin Yu.A., Belykh A.A. Ontological model of the marketing research process for formalizing a traceable chain from hypothesis to key performance indicators [In Russian]. Ontology of Designing.
