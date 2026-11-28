# Происхождение входов

Сборка использует два оригинальных ZIP.

| Роль | Архив | SHA256 |
|---|---|---|
| Шаблон SOL1 и согласованный план | `coursework_report_preparation_20261127.zip` | `ecb7d6a4496076928c678ff7b7181a8afaa588379f6f1e004a2b60b7e9e6139a` |
| Принятые исходные записи SOL6.2 | `coursework_report_source_bundle.zip` | `ce249e59d69906201e908918da7ae100c2c519c204c3508bc8deee8521550eaf` |

Исходный ZIP распакован отдельно. Проверены SHA256 587 файлов, реестры по семействам, ключи шагов, групп и ответов, F6 clock domains, маски и units. Для нормализованных файлов [пофайловый provenance](../data/provenance.json) даёт пути внутри исходного ZIP, хеши SHA256, locators, mapping и удалённые поля. [Адаптер](../scripts/adapt_source_bundle.py) воспроизводит данные из неизменённого исходного ZIP. Формулы, группировки, выборки и графики находятся в [analysis.ipynb](../analysis.ipynb).

## Поля и границы

- `checkpoint_key` сохраняет lineage θ200(old) и θ200(new). Таблица T03 main использует пять AR repeats на checkpoint. Отдельная T03 сохраняет все 18 исходных условий.
- `length` вычислено из сохранённых token IDs с их исходной EOS-конвенцией. Сокращённый JSONL сохраняет `loss_mask_tokens` и точную маску (ширину и интервалы единиц). Для повторного извлечения токенов и rescoring текста нужен исходный ZIP. Old format labels перенесены из per-response audit. В notebook сверяется соответствие длины ширине padded batch, которую использует native `clip_ratio`.
- Для F6 сохранены точные integer monotonic ns. Clock ID хеширует canonical [boot ID, clock implementation, monotonic offset]. До сокращения проверены сопоставимость с trainer и reward clocks, привязка к phase bounds и join к ответам. Привязка к UTC и исходные домены доступны в source ZIP.
- Initialization берётся из 45 прямых receipts. Для 30 command receipts сохранён их собственный scope. У всех 15 AR repeats command wall отсутствует. Fit-series и checkpoint save сохранены с собственными границами. Поле stop_reason сохраняет исходный null.
- `data/ar_telemetry/` содержит AR samples, phases и ключи их пересечений для приложения A6. Порядок sample lines сохранён. GPU UUID и прямые идентификаторы clock domain удалены, GPU index и hash clock domain сохранены. `data/panels.json` фиксирует происхождение панелей и counts пересечений. `data/integration.json` содержит pinned baseline-контекст.
- Native показатели и их границы сверяются по `METRIC_DEFINITIONS.md` и `evidence/metric_source_pins.json` внутри исходного ZIP. Входные настройки ссылаются на SHA256 effective YAML. Пустые поля означают отсутствие сохранённого значения для выписанного поля.

Превью `docs/assets/` и receipts прежних попыток SOL1 сохранены как история подготовки. Новый kernel строит результаты из CSV/JSONL и записывает их в `tables/` и `figures/`. [Численная сверка](check_evidence/mac_reference_reconciliation.json) указывает сопоставленные поля и SHA256 ранее сохранённых Mac CSV. Эти CSV не являются входом notebook.

Атрибуция компонентов приведена в `docs/licenses/`. GSM8K используется как источник вопросов/ground-truth, VERL и codetiming — источники определений исторических метрик. Отдельная публичная лицензия coursework-проекта отсутствует.

## Диагностический DSpark

Источник — локально сохранённый `new_ar_dspark_20261124/ar_dspark_test160_20261124/`, принятый `provenance/reviews/dspark/run_registry.csv`. Десять попыток сверены с общим export registry и `analysis_20261124/dspark_final_source_check/run_registry.csv`. Все прочитанные файлы из export сверены с SHA256 в export manifest. [DSpark provenance и locators](../data/dspark/provenance.json) · [Адаптер](../scripts/adapt_dspark.py)

Актуальный N3 использован как карта расчётов. Сверка с CSV из `dspark_final_source_check` выполнена после пересчёта. Отчёт `DSPARK_FINAL_ANALYSIS_REPORT.md` (локальный файл в Downloads, SHA256 `8662f8094de1455b9fbe99fc4a3d307c13de329b939be9aef424c1dce6c196c1`) и `PLANNER_AR_DSPARK_RESULTS_2026-11-26.md` (там же, SHA256 `fd8578385782397a15508566821339dc41b3951b402ad8342fee9263d265a37f`) служили навигацией и сверкой. Loss-integrity audit, его evidence hash и хеш N3 закреплены в DSpark provenance. Из расчётов исключено дефектное поле sidecar `scalars.pg_loss`.

### Статус исходного флага `GPU_VERIFICATION_PENDING`

Флаг `fixed_probe.runtime_status` в [metric_definitions.json](../data/dspark/metric_definitions.json) относится к этапу CPU-fix. Тогда прошли CPU fixtures, а запуск на GPU и проверки runtime ещё ожидались. Файл сохранён побайтно, SHA256 `52383adfb9899762ccfdc55c08f8f9d2c35ebc294ab613e2d5135a1faebebac4`.

**Main-приёмка на исходном стенде.** `provenance/reviews/dspark/result.json` и десять `theta*_validation.json` фиксируют PASS для десяти запусков. Сохранены 110 PASS probe states, states 0–10 для каждого старта, и 400 applied optimizer attempts, 0 skipped. Fixed probe покрывает forward на фиксированных префиксах и сохранённые KL/NLL, counts и таймеры. Main-квитанции синхронизации охватывают первый Q-проектор target по TP-срезам. Проверка private drafter в main использует выборочный хеш первых и последних 64 значений каждого private-тензора. [Probe states](../tables/D02_probe_states.csv) · [Сверка источников](check_evidence/dspark_reference_check.json)

**Отдельные smoke.** Sampler PASS покрывает compiled `_verify`, selected-token logprobs и native stop predicate на поданных logits при T=1 без фильтров, с proposal lengths 2 и 7. θ200 smoke PASS покрывает один двухшаговый запуск, probe states 0–2 и восемь applied attempts. В его каталоге сохранены probe-invariance и full private drafter receipts. Оба smoke находятся вне main-матрицы.

**Loss и Mac.** Loss-аудит сверил 100 native шагов и 822 sidecar microbatches. Проверка objective и градиентов на искусственных входах была CPU fixture. Receipt Mac фиксирует полный CPU Run All на сохранённых записях. [Receipt из распакованного вычислительного ZIP](check_evidence/mac_dspark_final_zip_execution_receipt.json)

Эти подтверждения ограничены указанными тестами и запусками. 110 PASS probes не подтверждают полный GPU/autograd-путь, все режимы CUDA/FSDP2 и sampler, идентичность всех весов модели или дополнительную GPU-стоимость диагностик.

Исходные пути ниже отсчитываются от рабочего корня Mac. Для путей `provenance/...` добавьте префикс `new_ar_dspark_20261124/ar_dspark_test160_20261124/`.

| Квитанция или описание | Исходный путь |
|---|---|
| CPU-fix этап | `provenance/accepted_dspark/cpu_fix_report.md` |
| Main-приёмка | `provenance/reviews/dspark/result.json` и `theta*_validation.json` в том же каталоге |
| Compiled sampler smoke | `provenance/excluded/dspark/sampler/attempt-422d1e7d65b04e279416210b9ea59ea1/validation.json` |
| Двухшаговый θ200 smoke | `provenance/excluded/dspark/smoke-theta200/attempt-06b46e8d233f4883b919517efb0ac0e7/validation.json` |
| Loss-integrity audit | `analysis_20261124/dspark_loss_integrity_audit/DSPARK_LOSS_INTEGRITY_AUDIT.md` |
| Сверка main-экспорта | `analysis_20261124/dspark_final_source_check/DSPARK_FINAL_SOURCE_CHECK.md` |
