# Проверка воспроизведения на Mac

**PASS на macOS 26.7 arm64.** Свежий CPU kernel, 16 из 16 code cells. Позиции в notebook с нумерацией от 1: 2, 4, 6, 8, 9, 11, 12, 14, 15, 17, 18, 19, 20, 22, 24, 26. Перед запуском из распакованного snapshot очищены outputs всех ячеек и каталоги результатов. Kernel стартовал через TCP loopback. Прежние блокировки TCP/IPC относятся к среде SOL1.

Созданы **20 CSV, 1 JSON receipt аналитических проверок и 10 рисунков** в PDF и PNG (20 файлов). Основной набор F1–F6 просмотрен по свежим PNG. Расчёт использует относительные пути. Превью из `docs/assets/` не читаются.

## Проверено самостоятельно

- SHA256 587 файлов исходного ZIP, типы данных, totals и joins. Матрица 45 runs, 1080 native steps, 27 520 short-run responses и 192 F6 requests. Тренерные записи логические, без повторного суммирования rank/worker.
- В notebook проверены входной manifest, непрерывность шагов, ключи и 16×4 short-run группы. Индивидуальные длины, reward и mixed groups совпали с native counters. Маски и длины воспроизвели native clip_ratio всех 430 коротких шагов.
- F6. 64 записи для каждого θ0, θ200(new) и θ450. Проверены точные integer ns, связи с ответами и совпадение engine, reward и trainer clock domains. Сверены request envelope и два completion tail interval с сохранённой таблицей Mac.
- Проверка с прежними CSV Mac. Совпали выбранные native значения 930 исторических/сравнительных шагов, включая KL, grad_norm и reward, итоги 28 сравнений и обоих trainings, 15 AR runs и три checkpoint summary. Для счётчиков строгое равенство. Для конечных float `atol=1e-9`, `rtol=1e-12` учитывают разный порядок суммирования сохранённых неокруглённых binary64. Максимальное наблюдавшееся абсолютное расхождение в этой сверке — около `1.14e-13`.
- Initialization 45/45 из прямых receipts. 30 command receipts, 15 AR command wall N/A. Fit-series и save имеют собственные поля, generation не суммируется повторно с измеренными шагами.

[Receipt выполнения](check_evidence/mac_reproduction_receipt.json) · [Сверка со старыми CSV и их SHA256](check_evidence/mac_reference_reconciliation.json) · [Итоговые notebook assertions](../tables/analysis_validation.json)

## Журнал изменений

- Написан воспроизводимый адаптер ZIP → CSV/JSONL. При переносе сохранены lineage, точные integer timestamps, маски, источники таймеров, old format labels. Для A6 передана нормализованная phase/host telemetry.
- Усилены проверки joins и counts, настроено round-trip чтение float. Проверки коротких серий используют длину из token IDs и независимо хранящуюся маску. Notebook выводит сохранённые отдельно initialization, command wall, fit-series и checkpoint-save интервалы.
- T03 main собирает согласованный повторный AR-ориентир из уже рассчитанной T04 и сохраняет исходную T03 отдельно. T01 выводит сохранённые поля effective config и их SHA256. Выборки и определения метрик F1–F6 прежние.
- Headless Agg больше не вызывает `plt.show()`. Inline-превью читается из PNG, записанного этой же ячейкой. Runner исключает локальный venv из проверочной копии и указывает позиции выполненных ячеек.

## Команды

Из корня распакованного отчёта:

```sh
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -B scripts/run_reproduction.py --fresh-copy --evidence-dir ../reproduction_check_01
```

[Фактические версии](environment.md) записаны из Mac CPU venv. Чтобы повторить сверку с сохранёнными CSV из рабочей директории исходного анализа, используйте `.venv/bin/python -B scripts/reconcile_saved_references.py --tables tables --references /path/to/coursework_analysis_20261120_102304`.

## Передача SOL1

- Полный запуск F1–F6 прошёл. Для расчёта фактической стоимости T6 нужна billing receipt. N/S/L остаётся документированной конфигурацией, обоснование выбора ожидает подтверждения.
- В заготовке отсутствовали генераторы фазового графика old AR A3 и выбранного timeline A6. Сохранены old-format таблица, native phase timings и host telemetry. Выбор представления A3/A6 и проверка интерпретаций остаются у SOL1.
- SOL1 отдельно проверяет расчёты, формулировки и материалы для SOL2.
