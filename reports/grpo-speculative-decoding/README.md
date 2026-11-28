# Спекулятивная генерация в цикле GRPO

Финальная редакция 1.0 от 28 ноября 2026 г. · Andrew Kuksa

[PDF](package/report/coursework_report.pdf) · [LaTeX](package/report/main.tex) · [Выполненный notebook](package/analysis.ipynb) · [Переносимые данные](package/data/) · [Результаты](package/tables/) · [Квитанция вёрстки](package/report/PLACEMENT_CHECK.md)

## Архивы

| Файл | SHA256 |
|---|---|
| [Полный комплект](https://github.com/andrew52522/coursework_deepspec_rl_rollouts/releases/download/coursework-report-v1.0/coursework-report-v1.0.zip) | `78d50b10db1d771164fa3859faceafad53808445516409535065049f0268dd00` |
| [Overleaf ZIP](https://github.com/andrew52522/coursework_deepspec_rl_rollouts/releases/download/coursework-report-v1.0/coursework-report-overleaf-v1.0.zip) | `15047244671b35152842dd13f94bd9bfa689870a76e43b6855230a2d639e0665` |

[Release](https://github.com/andrew52522/coursework_deepspec_rl_rollouts/releases/tag/coursework-report-v1.0) · [SHA256SUMS](https://github.com/andrew52522/coursework_deepspec_rl_rollouts/releases/download/coursework-report-v1.0/SHA256SUMS) · [Пофайловый manifest](package/manifest.sha256)

## Воспроизведение анализа

Инструкции CPU-запуска и зависимости приведены в [README комплекта](package/README.md#воспроизведение-анализа). Notebook выполнен в свежем ядре. Квитанция закрытой вычислительной сборки подтверждает 23 из 23 ячеек, 35 CSV и 14 вычисленных рисунков в PDF и PNG. [Квитанция](package/docs/check_evidence/mac_dspark_final_zip_execution_receipt.json) · [Provenance](package/docs/provenance.md)

## Сборка отчёта

Из package/report выполните tectonic --keep-logs main.tex. Для стандартного TeX Live подходит latexmk -xelatex main.tex. В Overleaf выберите main.tex и XeLaTeX. Экспорт проверен локально после распаковки через Tectonic 0.17.0. Сборка в самом Overleaf не выполнялась. [Инструкции сборки](package/report/README.md)
