# 5. Диагностический DSpark

Десять HF-стартов θ₀…θ₄₅₀ с шагом 50 продолжались на 10 локальных GRPO-шагов при seed 42 на одной test160. AdamW и constant scheduler создавались заново. Это дизайн локального продолжения со стартовыми весами. [Паспорт](../tables/D00_run_passport.csv)

**Reward и обучающий сигнал.** На десятишаговых окнах θ₀ → θ₄₅₀ strict reward составил 53,75% → 87,1875%, mixed fraction — 51,875% → 20,625%. Четыре из 100 батчей имели полностью нулевые reward advantages. На них зарегистрировано 16 applied optimizer attempts. θ₄₅₀ / step 1 содержит ошибочный ответ длиной 2 482 валидных токена с A≈−0,866024. Это 40,86% сигнальных токенов данного батча. Доля сигнальных токенов не измеряет долю фактического градиента. [D1](../figures/D01_reward_groups.png) · [Шаговые числа](../tables/D01_reward_steps.csv) · [Пример](../tables/D01_long_answer_example.csv)

**Policy на фиксированных префиксах.** 110 состояний прошли PASS. Стартовый full-vocab KL(actor ‖ θ₀) на 128 фиксированных позициях — 0 при θ₀ и около 0,09711 nats при θ₄₅₀. Локальные разности state10−state0 имеют оба знака. Probe KL и исторический native actor KL относятся к разным определениям. CE/NLL на 3 888 response tokens характеризует вероятности конкретных эталонных решений. [D2](../figures/D02_fixed_probe_kl.png) · [Все состояния](../tables/D02_probe_states.csv) · [KL/CE endpoints](../tables/D02_probe_kl_nll_endpoints.csv)

**Концентрация importance weights.** Измерены old/rollout token и sequence до обновления батча и current/old token на каждом optimizer attempt. DP partials объединяются по N и весовым суммам. Raw/bounded дают 1200 строк измерений, число логических optimizer attempts — 400. Высокий token ESS совместим с изменением actor. [D3](../figures/D03_ess.png) · [ESS](../tables/D03_ess_measurements.csv) · [Определения](../docs/data_dictionary.md#связанные-входы-dspark)

**Acceptance.** Pooled acceptance θ₀ → θ₄₅₀ составил 65,4948% → 65,4292%, первый rollout — 63,1775% → 58,2468%. Pooled использует отношение сумм. При наблюдавшемся proposed = 7×verify accepted/verify пропорционален тому же acceptance. Причина стабильности pooled acceptance и прекращение обучения не установлены по этим наблюдениям. [D4](../figures/D04_acceptance.png) · [Итоговая таблица](../tables/D05_findings.csv)

**Связь с разделом 7.** Измеренные command wall и этапы сведены отдельно в D06. Probe0 входит в initialization, probes 1–10 — в trainer steps. [Бюджет](../tables/D06_diagnostic_budget_total.csv)
