# Комплект Mac с DSpark

Архив `coursework_report_mac_dspark_20261127_r2_docs.zip` содержит корневой каталог `coursework_report/`, выполненный notebook, данные, manifests, 35 CSV и 14 рисунков по два формата. F1–F6 относятся к прежним сравнениям и AR. D1–D4 относятся к отдельной диагностической серии.

```sh
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -B scripts/run_reproduction.py --fresh-copy --evidence-dir ../reproduction_dspark_01
```

[Отчёт выполнения](reproduction_check.md) · [Окружение](environment.md) · [Действующий handoff](PLANNER_HANDOFF.md)

Редакция r2-docs уточняет provenance и включает [receipt выполнения исходного ZIP](check_evidence/mac_dspark_final_zip_execution_receipt.json). Вычислительная версия прежняя. Исходный архив `coursework_report_mac_dspark_20261127.zip` сохранён рядом.

После закрытия r2-docs рабочая папка дополнена LaTeX-основой и редакционными уточнениями. Действующий `manifest.sha256` в рабочей папке учитывает эти изменения. Квитанция выполнения относится к вычислительному ZIP r2-docs. Команда пробной вёрстки и источники оформления записаны в [report/README.md](../report/README.md).
