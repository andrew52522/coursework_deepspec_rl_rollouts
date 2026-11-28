# Факты для редакции инженерного раздела

Пути отсчитываются от coursework_analysis_20261120_102304. E — data/techreport_export_20261120_100755_SoCKWk. C — E/source_project/logs/compare3_test160_stage1_6x8ap6w_/stage2_nd_msbzx. P — coursework_report_source_bundle/evidence. D — new_ar_dspark_20261124/ar_dspark_test160_20261124.

- **DSpark.** Принятый профиль использует Markov draft с плотными logits, confidence head, K=7 и TP=2. Adaptive verification выключена. Интеграция проверяет совместимость головы и TP, включает перенос actor → target и восстанавливает веса, затем KV cache. Источники: C/conditions/06_dspark_theta0/launch.sh, E/source_project/scripts/grpo/run_dspark_grpo_2x4090.sh:259, E/installed_sources/verl/workers/engine_workers.py:728.
- **DeepSpec DFlash.** Используется DFlash backbone vLLM. В layout DeepSpec первый предлагаемый токен семплируется из позиции anchor. При K=7 адаптер v2 использует семь query-позиций. Подключены checkpoint с адаптированными метаданными и speculator.py v2. Источники: C/conditions/08_deepspec_theta0/launch.sh, E/source_project/patches/dflash_deepspec_v2/adapter.patch и model/config.json.
- **ZLab DFlash.** Подключён checkpoint block-16 через штатный DFlash layout vLLM с anchor как bonus token. Для сравнения задано K=7, маршрут загрузки штатный, sample_from_anchor выключен. Источники: C/conditions/10_zlab_theta0/launch.sh:195 и :268, E/source_project/scripts/grpo/run_zlab_grpo_pilot10_Nstjvp.sh:262.
- **EAGLE-3.** Штатный путь EAGLE-3 получает скрытые состояния пяти слоёв target. Метаданные адаптированы к Eagle3Qwen3ForCausalLM с индексами 2, 10, 18, 26, 34. Manifest фиксирует отсутствие отдельного runtime patch EAGLE-3. Источники: C/conditions/15_eagle3_theta0/launch.sh, E/source_project/patches/eagle3_deepspec_v1/manifest.json.
- **n-gram.** Штатный proposer ищет повторение в последовательности токенов и предлагает его продолжение. Центральные запуски используют model runner V1, sleep level 1 и per-request speculative metrics в режиме summary. У остальных методов центральной матрицы runner V2. Источники: C/conditions/17_ngram_theta0/launch.sh, E/source_project/scripts/grpo/run_ar_ngram_grpo_2x4090.sh:43 и :246.

Общий адаптер извлекает proposed, accepted и verify из outputs[0].spec_decode_metrics. Async server возвращает token IDs, доступные log-probabilities и метаданные результата. Trainer суммирует speculative counters по траекториям. Источники: E/source_project/patches/verl-6093e007-dflash-online.patch:1, E/installed_sources/verl/workers/rollout/vllm_rollout/vllm_async_server.py:732.

## Синхронизация

| Что передавалось | Что проверялось | Охват | За границей проверки |
|---|---|---|---|
| Параметры target из actor через weight-update | Первый q_proj после загрузки совпадает с соответствующим TP-срезом actor payload. Хеш проверяется перед rollout | Центральная матрица: 18 запусков × 11 состояний × 2 TP-sреза, 396 квитанций after-sync. Для диагностического DSpark есть отдельные квитанции main-приёмки | Равенство остальных весов target |
| Отдельные параметры drafter загружались своим loader. Actor payload передавался в target | Хеш первых и последних 64 значений каждого private-параметра. Общие параметры исключены по data_ptr | Три старта каждого из четырёх нейронных методов центральной матрицы, два TP rank, версии синхронизации 0–10. Для диагностического DSpark — выборочный аудит main и отдельный полный private fingerprint двухшагового smoke | Полное побитовое равенство private drafter в main, свойства общих параметров и всего GPU/autograd-пути |

Источники: C/audit_code/cw_e2e.py:125–175, E/runs/comparison_new/*/e2e/weights_*.json, D/provenance/reviews/dspark/theta*_validation.json, D/provenance/excluded/dspark/smoke-theta200/attempt-06b46e8d233f4883b919517efb0ac0e7/validation.json.

## Исторический native KL

| Серия | Estimator | Mask и агрегация | Коэффициент | Effective config |
|---|---|---|---|---|
| GRPO200 | low_var_kl, k3 на выбранных токенах. d=clip(ref_logp−actor_logp,−20,20), k3=clip(exp(d)−d−1,−10,10) | response_mask, token-mean с эффективным глобальным знаменателем и DP-нормировкой. Для окон усредняется native step scalar | actor/kl_loss логирует kl_loss. В objective входит 0.001 × kl_loss | P/runs/dspark_grpo200_measure_v1_2x4090_20261118_152008_9f71LN/resolved_config.yaml:99 и :107 |
| GRPO450 | тот же estimator | та же маска и режим | то же | P/runs/dspark_grpo450_measure_v1_2x4090_20261119_132730_BBvKk6/resolved_config.yaml:99 и :107 |

VERL закреплён на 6093e007cc341973c9d9a6fb3867a85976c7c458. См. P/pinned_verl/verl/workers/utils/losses.py:132–142, P/pinned_verl/verl/trainer/ppo/core_algos.py:1172 и :2239, P/metric_source_pins.json. Исторический engine импортирует ppo_loss и передаёт actor config. Определение прослежено по pinned-коду и effective YAML. Отдельные копии установленных losses.py и core_algos.py из контейнеров обоих исторических запусков не сохранены. Native KL использует sampled response. Диагностический full-vocabulary fixed probe определён отдельно.

## Ground truth и probe

Исторический и новый сохранённые scorers совпадают побайтно. Подтверждены срез 300 символов, последнее совпадение после #### с одним пробелом, удаление запятых и строковое сравнение. Ground truth берётся из reward_model.ground_truth строки подготовленного GSM8K parquet. prepare_data_200.py и prepare_data_450.py копируют его из train, prepare_extension.py сверяет поле test160 с manifest. Historical reward receipt закрепляет поле старой train-heldout панели. Прослеживание относится к использованным обработанным parquet и панелям.

Источники: E/installed_sources/verl/utils/reward_score/gsm8k.py:20–71, E/source_project/logs/grpo_dspark200_Nstjvp/prepare_data_200.py:22–128, E/source_project/logs/grpo_dspark450_20261119_125559_0WYwrH/prepare_data_450.py:22–128, C/prepare_extension.py:197, P/old_reward/verification_receipt.json, D/common/test160/manifest.json. Эталонное продолжение для fixed-probe берётся из test.parquet → extra_info.answer. См. D/common/fixed_probe/probe_manifest.json. Два способа агрегации NLL определены в D/provenance/accepted_dspark/diagnostic_math.py:85.
