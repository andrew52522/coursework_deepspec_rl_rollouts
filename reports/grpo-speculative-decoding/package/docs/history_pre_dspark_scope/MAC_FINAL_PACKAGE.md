# Где находится выполненный комплект

Основной комплект по сообщению SOL6.2:

```text
/Users/andrew/ml/coursework_analysis_20261120_102304/coursework_report_build_20261127.n5JUfNE5/coursework_report_mac_20261127.zip
```

Внутри — `coursework_report/analysis.ipynb`, данные, 20 CSV и 10 рисунков PDF/PNG, requirements и документация. SOL6.2 сообщил о повторном выполнении 16/16 code cells из финального ZIP в свежем CPU kernel, совпадении CSV побайтно, проверке SHA256/ключей/joins/clock domains.

Подтверждающие файлы на Mac:

```text
/Users/andrew/ml/coursework_analysis_20261120_102304/coursework_report_build_20261127.n5JUfNE5/coursework_report/docs/reproduction_check.md
/Users/andrew/ml/coursework_analysis_20261120_102304/coursework_report_build_20261127.n5JUfNE5/delivery_proof_02/evidence/reproduction_receipt.json
```

Среда по сообщению: macOS 26.7 arm64, Python 3.13.15, NumPy 2.3.5, pandas 2.2.3, Matplotlib 3.10.8, ipykernel 6.30.1.

Команда из корня комплекта:

```bash
.venv/bin/python -B scripts/run_reproduction.py --fresh-copy --evidence-dir ../reproduction_check_01
```

**Граница передачи.** Байты этого Mac ZIP в среду SOL1 не передавались. Настоящая компактная передача не является копией конечного выполненного notebook и не содержит его новых outputs. Для чтения финального кода и новых изображений планировщику следует передать этот Mac ZIP вместе с компактной передачей. Повторное исполнение SOL1 сейчас не требуется по указанию пользователя.

Ни checksums самого Mac ZIP, ни имена всех 20 итоговых CSV не восстанавливаются из предположений. Источники численных опор и превью настоящей передачи подписаны отдельно.
