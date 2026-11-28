# Сведения для последовательного написания

Пути относительно каталога report. Числа взяты из принятой вычислительной сборки r2-docs.

## А. Паспорт стенда

Для основных 4B-серий профиль включает две RTX 4090, vLLM 0.29.0, PyTorch 2.13.0+cu130, BF16 actor и rollout, FSDP2 на двух GPU, rollout TP=2/DP=1. Offload выключен для actor parameters и optimizer, включён для reference. Sampling: T=1, top-p=1, top-k=−1, 16×4, cap 3000. AdamW с constant LR 1e−6, один PPO epoch, mini-batch 4 группы, resume disabled. Четыре optimizer calls на полный шаг по конфигурации. Для AR и DSpark fresh optimizer/scheduler подтверждены launch receipts. [T01](../tables/T01_settings_by_run.csv) · [Паспорт DSpark](../tables/D00_run_passport.csv) · [Аудит precision и runtime для AR/DSpark](../../../analysis_20261124/sol62_precision_migration_20261125/PRECISION_AUDIT.md)

| Серия | Отличие стенда или runner | Продолжение и панель | Источник |
|---|---|---|---|
| Ранний integration baseline | Одна RTX 4070 Laptop GPU, native Linux, vLLM V2, Qwen3-0.6B, FSDP2/BF16 actor. Sampling и offload в snapshot не указаны | 4×16, cap 512, два configured optimizer calls, GSM8K | [integration.json](../data/integration.json), [отчёт baseline с совпавшим SHA256](../../../data/techreport_export_20261120_100755_SoCKWk/source_project/reports/2026-10-07_1x4070_grpo_baseline.md) |
| GRPO200 | Общий профиль, V2 | Самостоятельное обучение, 200 шагов, 3 200 train-вопросов | T01 и [panels.json](../data/panels.json) |
| comparison_old | Общий профиль, V2. Одна сохранённая hardware receipt указывает 67,4 GB RAM хоста | θ₀ и θ₂₀₀(old), по 10 local steps, 160 train-вопросов вне GRPO200 | T01, [T02](../tables/T02_old_comparison.csv), panels |
| GRPO450 | Общий профиль, V2 | Самостоятельное обучение, 450 шагов, 7 200 train-вопросов | T01 и panels |
| comparison_new | **n-gram V1**, пять остальных V2 | 6 методов × 3 старта × 10 шагов, test160 | T01, [исходная T03](../tables/T03_central_original_runs_and_new_AR_normalization.csv), panels |
| AR repeats | Другой стенд, две RTX 4090 и V2. ECC disabled на обеих по preflight | Fresh optimizer/scheduler, seeds 42–46, 3 старта, test160 | T01, [T04](../tables/T04_ar_repeat_summary.csv), [preflight](../../../new_ar_dspark_20261124/ar_dspark_test160_20261124/provenance/hardware/new-server-preflight.2rvb_c1p/gpu.stdout) |
| DSpark diagnostics | Две RTX 4090, V2, diagnostic overlays, тот же BF16/FSDP2 профиль | Fresh optimizer/scheduler, 10 стартов, seed42, test160. 400 applied, 0 skipped | [DSpark provenance](../data/dspark/provenance.json), [optimizer attempts](../tables/D00_optimizer_attempts.csv) |

Legacy effective configs закреплены в T01 через config_source_id и config_sha256. DSpark источники — integration_config.yaml и config_evidence.json принятых попыток, locators в DSpark provenance. Mac preflight: new_ar_dspark_20261124/ar_dspark_test160_20261124/provenance/hardware/new-server-preflight.2rvb_c1p/gpu.stdout. Варианты раннего smoke и разных серверов не объединяются в контролируемый эксперимент.

## Б. Карта рисунков и таблиц

Номера соответствуют текущему PDF. Все ссылки в отчёте задаются через labels. Полная последовательность приведена в [квитанции вёрстки](PLACEMENT_CHECK.md).

| ID | Номер | Файл | Раздел | Подпись |
|---|---:|---|---|---|
| F1 | рис. 1 | ../figures/F01_training450_native.pdf | 3 | Native reward, KL и grad norm |
| F2 | рис. 2 | assets/F02_methods_report.pdf | 3 | Generation и полный шаг с новым AR |
| F3 | рис. 3 | ../figures/F03_acceptance.pdf | 3 | Pooled acceptance центральной матрицы |
| F4 | рис. 4 | assets/F04_ar_report.pdf | 4 | Generation и throughput по AR-повторам |
| F5 | рис. 5 | ../figures/F05_ar_batch_boxplots.pdf | 4 | Generation по локальным шагам AR |
| F6 | рис. 6 | ../figures/F06_request_completion_tail.pdf | 4 | Завершение AR requests, seed 42, step 8 |
| D1 | рис. 7 | ../figures/D01_reward_groups.pdf | 5 | Reward и состав групп DSpark |
| D2 | рис. 8 | ../figures/D02_fixed_probe_kl.pdf | 5 | Fixed-probe KL на старте и Δ за 10 шагов |
| D3 | рис. 9 | ../figures/D03_ess.pdf | 5 | Три семейства ESS/N |
| D4 | рис. 10 | ../figures/D04_acceptance.pdf | 5 | Pooled, первый rollout и шаги DSpark |
| A3 | рис. 14 | assets/ar_old_theta0_vs_theta200.pdf | 8 | Фазы исторического AR, θ₀ и θ₂₀₀(old) |
| A6 | рис. 16 | assets/ar_telemetry_report.pdf | 8 | GPU telemetry и покрытие 15 AR runs |
| T1 | табл. 1 | ../tables/T01_settings_by_run.csv | 1 | Паспорт стенда |
| T2 | табл. 3 | ../tables/T02_old_comparison.csv | 2 | Старое сравнение и исторический AR |
| T3 | табл. 5 | ../tables/T03_main_comparison_with_repeated_AR.csv | 3 | Центральное сравнение с повторным AR |
| T4 | табл. 6 | ../tables/T04_ar_repeat_summary.csv | 4 | Mean, sample SD и pooled TPS |
| T5 | табл. 8 | ../tables/T05_findings_and_limits.csv | 6 | Наблюдения и ограничения |
| T6 | табл. 9 | ../tables/T06_budget_by_family.csv и ../tables/D06_diagnostic_budget_total.csv | 7 | Бюджет по семействам и диагностика |

Связанные диагностические таблицы: ../tables/D00_run_passport.csv, ../tables/D00_optimizer_attempts.csv, ../tables/D01_reward_windows.csv, ../tables/D02_probe_kl_nll_endpoints.csv, ../tables/D03_ess_measurements.csv, ../tables/D04_acceptance_checkpoints.csv, ../tables/D05_findings.csv. Их нумерация зависит от размещения в §5 либо §8.

A3 скопирован из eda_outputs/ar_old_new_pairs/ar_old_theta0_vs_theta200.pdf, SHA256 4386267dcbc2575660ae2c578edfca4e9c92a9cf6a17fc0ca8794aa4ddad8d16. A6 скопирован из analysis_20261124/figures/06_telemetry_phase_summary.pdf, SHA256 1563240179a0854170f511606c919ef615a81607f3a16cfb484f36d6b847ee65. Coverage A6 взято из сохранённой analysis_20261124/tables/12_telemetry_coverage.csv.

## В. Центральное сравнение

Исходные runs. Response tokens за 10 шагов. Время в с/шаг, throughput в токенах/с generation. [Исходные и нормированные столбцы](../tables/T03_central_original_runs_and_new_AR_normalization.csv)

| Метод | Checkpoint | Response tokens | Generation | Полный шаг | Throughput |
|---|---:|---:|---:|---:|---:|
| AR | 0 | 163266 | 43,659 | 57,461 | 373,961 |
| AR | 200 (new) | 164178 | 46,267 | 60,034 | 354,850 |
| AR | 450 | 165589 | 46,467 | 60,186 | 356,361 |
| DSpark | 0 | 165241 | 12,064 | 26,046 | 1369,692 |
| DSpark | 200 (new) | 164548 | 13,298 | 26,946 | 1237,351 |
| DSpark | 450 | 166545 | 12,298 | 26,012 | 1354,275 |
| DeepSpec DFlash | 0 | 167933 | 13,059 | 26,900 | 1285,908 |
| DeepSpec DFlash | 200 (new) | 166187 | 12,495 | 26,108 | 1330,055 |
| DeepSpec DFlash | 450 | 167752 | 13,901 | 27,836 | 1206,790 |
| ZLab DFlash | 0 | 163754 | 13,456 | 26,922 | 1216,923 |
| ZLab DFlash | 200 (new) | 165195 | 13,860 | 27,469 | 1191,867 |
| ZLab DFlash | 450 | 166443 | 14,057 | 27,617 | 1184,046 |
| EAGLE-3 | 0 | 164822 | 16,050 | 29,723 | 1026,937 |
| EAGLE-3 | 200 (new) | 162147 | 14,678 | 28,232 | 1104,700 |
| EAGLE-3 | 450 | 167446 | 16,075 | 29,696 | 1041,655 |
| n-gram | 0 | 166102 | 33,892 | 47,620 | 490,099 |
| n-gram | 200 (new) | 162585 | 33,501 | 47,130 | 485,320 |
| n-gram | 450 | 165353 | 36,104 | 49,798 | 457,991 |

Повторный AR. Среднее по runs ± sample SD, pooled TPS отдельно. [Точная сводка](../tables/T04_ar_repeat_summary.csv)

| Checkpoint | Repeats | Generation, с/шаг | Полный шаг, с/шаг | TPS по runs | Pooled TPS |
|---|---:|---:|---:|---:|---:|
| 0 | 5 | 28,399 ± 1,726 | 40,921 ± 1,850 | 585,773 ± 32,071 | 584,220 |
| 200 (new) | 5 | 27,269 ± 0,781 | 39,699 ± 0,819 | 600,140 ± 16,585 | 599,764 |
| 450 | 5 | 27,628 ± 1,259 | 40,075 ± 1,300 | 605,326 ± 24,359 | 604,457 |

В верхней таблице все значения принадлежат исходным запускам. В T03 поля S_gen_new_AR и S_GRPO_new_AR делят среднее соответствующего времени по новым AR repeats на время исходного run. S_TPS_new_AR делит TPS исходного run на средний run TPS новых AR repeats. Pooled TPS = суммарные токены / суммарный generation по пяти повторам. В T03 main AR-строки взяты из новой серии. В T02 исторические знаменатели остаются внутри старого сравнения.

## Г. Библиография

Ключи и URL записаны в [references.bib](references.bib). Статьи задают происхождение методов. Ссылки на карточки моделей фиксируют идентификаторы drafter. Revision/config hashes находятся в provenance эксперимента.
