# Спекулятивная генерация в GRPO

Финальная редакция отчёта 1.0 от 28 ноября 2026 г. [PDF](report/coursework_report.pdf) · [LaTeX](report/main.tex) · [Квитанция вёрстки](report/PLACEMENT_CHECK.md)

[analysis.ipynb](analysis.ipynb) выполнен на полном согласованном наборе в свежем CPU kernel на Mac. Входы содержат 55 runs, 1180 native steps, 33 920 индивидуальных ответов и 192 исходных запроса F6. Включена отдельная диагностическая серия DSpark. [План SOL1](docs/CONTENT_PLAN.md) · [Проверка воспроизведения](docs/reproduction_check.md)

## Воспроизведение анализа

Из корня распакованного комплекта:

```sh
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -B scripts/run_reproduction.py --fresh-copy --evidence-dir ../reproduction_check_01
```

Используйте новый каталог для каждого receipt. Runner очистит notebook outputs и его каталоги результатов в перемещённой копии, запустит свежий kernel и сохранит результат в `../reproduction_check_01/relocated_copy/coursework_report/`. Успешный запуск сообщает `PASS` и 23/23 code cells. Альтернатива в Jupyter — открыть notebook с корнем комплекта как рабочим каталогом и выбрать **Restart Kernel → Run All**.

Установка окружения выполняется отдельно. Анализ работает с локальными файлами на CPU, без доступа к серверу, GPU или весам. [Фактическое окружение](docs/environment.md)

## Сборка отчёта

Из корня комплекта:

    cd report
    tectonic --keep-logs main.tex

Для установленного TeX Live используйте latexmk -xelatex main.tex. LaTeX использует XeLaTeX, BibTeX и шрифт CMU Serif из TeX Live. [Порядок сборки и зависимости](report/README.md)

[ZIP Overleaf](overleaf/coursework-report-overleaf-v1.0.zip) включён в комплект. Overleaf-экспорт проверен локально Tectonic 0.17.0 после распаковки в отдельную папку. В сервисе Overleaf сборка не выполнялась. Основной документ — main.tex, компилятор — XeLaTeX. Библиография обрабатывается BibTeX.

## Проверка целостности

Из корня комплекта выполните:

    shasum -a 256 -c manifest.sha256

Notebook, входы и расчётные результаты в редакции 1.0 совпадают с закрытой вычислительной сборкой. Квитанция полного CPU-запуска сохранена в [docs/check_evidence/](docs/check_evidence/mac_dspark_final_zip_execution_receipt.json).

## Файлы

- `data/` — нормализованные измерения, абсолютные clock values F6 в целых ns, хеши и происхождение. [Контракт](docs/source_contract.md) · [Provenance](docs/provenance.md)
- `tables/` — пересчитанные CSV и машинный receipt notebook. T02 сохраняет старые AR-знаменатели. T03 main использует AR repeats, T04 показывает их mean/sample SD. T06 разделяет generation, сумму шагов, initialization и command wall.
- `figures/` — заново созданные F1–F6, D1–D4 и приложения в PDF и PNG. `docs/assets/` хранит прежние превью согласования.
- `scripts/adapt_source_bundle.py` — воспроизводимая нормализация исходного ZIP. Для регенерации только входов используйте `.venv/bin/python -B scripts/adapt_source_bundle.py /path/to/coursework_report_source_bundle.zip --output ../rebuilt_input`.

`command_wall` для 15 AR repeats остаётся N/A. Детальный `stop_reason` остаётся null. [Оставшиеся вопросы для SOL1](docs/reproduction_check.md)

Семь разделов идут от интеграции до бюджета. Диагностический DSpark расположен после AR. Его входы в `data/dspark/` воспроизводятся командой `.venv/bin/python -B scripts/adapt_dspark.py --workspace /path/to/original_mac_workspace --output data/dspark` в копии с ещё не созданным `data/dspark/`. Затем `.venv/bin/python -B scripts/refresh_manifests.py` обновляет общий release и hashes. [Передача планировщику](docs/PLANNER_HANDOFF.md) · [Материалы для SOL2](docs/SOL2_REVIEW_TASK.md)
