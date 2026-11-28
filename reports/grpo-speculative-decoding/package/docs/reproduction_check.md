# Проверка сборки с DSpark на Mac

Отдельная сборка выполнена на macOS 26.7 arm64, CPython 3.13.15, со свежим CPU kernel через TCP loopback. Исполнены 23/23 code cells. Runner очищает старые outputs и файлы результатов. [Receipt запуска из распакованного ZIP](check_evidence/mac_dspark_final_zip_execution_receipt.json) · [Окружение](environment.md)

- Итог: 55 запусков, 1180 логических шагов, 75520 ответов по native counters, 33920 индивидуальных ответов коротких серий. F6 содержит 192 request-записи.
- DSpark: 100 шагов, 6400 ответов, 1646900 returned tokens, 110 PASS probe states, 0 FAILED/missing. Из 400 optimizer attempts все applied, 0 skipped. Три семейства дают 1200 ESS-строк raw/bounded.
- Сверены 100 reward/advantage batches, 110 probe состояний, 1200 ESS строк и 100 acceptance rows с сохранёнными Mac CSV. Счётчики равны точно. Для float использованы `atol=1e-9` и `rtol=1e-12` из-за порядка операций с binary64. [Сверка](check_evidence/dspark_reference_check.json)
- Все 20 прежних CSV совпали. F1–F6 перегенерированы из прежних данных. D1–D4 просмотрены по PNG из Run All. Всего 35 CSV, 14 рисунков в PDF и PNG и один JSON validation.
- Loss-sidecar `scalars.pg_loss` не участвует в расчётах. Native PG и маски сверены с закреплённым аудитом. Нули и N/A сохранены по исходным определениям.

## Журнал дополнений

DSpark-адаптер соединяет raw/measurement responses, diagnostic records и E2E masks. Нулевой хвост RLE сохраняется в исходном виде. Notebook строит reward histograms, masked counts, probes, ESS через DP log-sums, acceptance и отдельный бюджет. Исходные артефакты и первая сборка сохранены. Прежний scope и receipt отмечены в историческом разделе.

## Команда

```sh
.venv/bin/python -B scripts/run_reproduction.py --fresh-copy --evidence-dir ../reproduction_dspark_01
```

Фактическая оплата GPU требует billing receipt. Подтверждённое обоснование N/S/L и решения по A3/A6 внесены в LaTeX-основу. [Передача SOL1/SOL2](PLANNER_HANDOFF.md)

## Регрессия прежних результатов

Сравнение проведено между прежней сборкой `coursework_report_build_20261127.n5JUfNE5/coursework_report/` и вычислительной версией DSpark из `coursework_report_mac_dspark_20261127.zip`.

- Все 20 прежних CSV совпали побайтно. [Сохранённая сверка, поле legacy_csv_byte_equal](check_evidence/dspark_reference_check.json)
- RGB-пиксели F1–F6 совпали по прежней проверке упаковки через PIL `ImageChops.difference`. Результат зафиксирован в отчёте публикации DSpark. Отдельного машинного receipt для PNG тогда не выпускалось.
- Неизменность основного AR-baseline и исторических знаменателей подтверждается прежней проверкой вычислительных ячеек и совпадением T02, T03 и T04.

## Редакция r2-docs перед LaTeX

Уточнён охват флага `GPU_VERIFICATION_PENDING` и добавлена точная копия прежнего receipt выполнения из распакованного вычислительного ZIP. Проверенный тогда архив `coursework_report_mac_dspark_20261127.zip` сохранён, SHA256 `a884c40b3c466effa760794e725955a1eecb5995dc5b579405a2635fe3d3ee3b`. [Пояснение в provenance](provenance.md) · [Receipt выполнения](check_evidence/mac_dspark_final_zip_execution_receipt.json)

Обновлены документация и корневой manifest. Notebook, код, данные, таблицы и рисунки в редакции r2-docs сохранены по SHA256. Run All и сравнение пикселей для этой редакции не повторялись.
