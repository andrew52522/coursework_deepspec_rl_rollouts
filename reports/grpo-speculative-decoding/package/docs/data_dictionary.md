# Словарь метрик

Обозначения: s — шаг; r — независимый run; Gᵣ=Σₛgᵣₛ — generation; Uᵣ=Σₛuᵣₛ — сумма полных измеренных шагов; Cᵣ=Σₛcᵣₛ — response-токены; K — число шагов. Отсутствующие значения сохраняются как N/A.

| Метрика | Формула / определение | Единица | Агрегация | Источник | Ограничение |
|---|---|---|---|---|---|
| Native generation | gₛ=`timing_s/gen` | с | шаг; Gᵣ/K по run | Native trainer metric, границы по версии кода | Не обязательно чистый decode/GPU time |
| Полный measured GRPO step | uₛ=`timing_s/step`; Uᵣ=Σuₛ | с | шаг/run | Native trainer timer | Не command wall; checkpoint-save boundaries проверяются отдельно |
| Initialization | Прямой timer init | с/run | Один receipt на run | initialization receipt | Не разность command−steps; не вычитается из gen вне его границ |
| Command wall | Прямой внешний timer команды | с/run | run | Command receipt | У AR repeats N/A; сумма фаз его не заменяет |
| Response tokens | Число итоговых response token IDs согласно исходной схеме | токены | ответ→шаг→run | Индивидуальные записи / проверенный native counter | Отличать от валидных loss-mask токенов и от prompt |
| Run throughput | Qᵣ=Cᵣ/Gᵣ | токен/с | run | Предыдущие два поля | Это отношение сумм, не mean шаговых TPS |
| Mean AR throughput | meanᵣ(Qᵣ) | токен/с | 5 runs одного checkpoint | AR repeats | Sample SD с ddof=1; зависимые steps не repeats |
| Pooled AR throughput | ΣᵣCᵣ/ΣᵣGᵣ | токен/с | 5 runs | AR repeats | В общем случае не совпадает с mean(Qᵣ) |
| Нормирование generation | meanᵣ(G_AR,r)/G_method | безразмерная | condition | Новые AR repeats и исходный method-run | Межсерийные условия раскрываются; не парный контроль |
| Нормирование полного шага | meanᵣ(U_AR,r)/U_method | безразмерная | condition | Те же серии | Не ускорение полного command wall |
| Acceptance | Σaccepted/Σproposed | доля/% | Все включённые steps | Trainer-level speculative counters | Среднее по запросам — другая метрика; worker-копии не суммируются |
| Accepted per verify | Σaccepted/Σverify | токены/verify | condition | Те же counters | При proposed=7×verify равно 7×acceptance, не независимый результат |
| Strict reward | Число response с reward=1 / число response | доля/% | шаг/run | Фактический scorer и rewards | Не доля полностью успешных групп; формат может влиять на reward |
| Mixed-group fraction | Число групп с 1–3 успешными из 4 / все группы | доля/% | шаг | Реальные group keys | Не независимая точность и не норма градиента |
| Native KL | Сохранённый `actor/kl_loss` по фактическому runtime | Native units | шаг/подписанное окно | Исторический trainer + код estimator | Меняются rollout-тексты; не расстояние между весами |
| Grad norm | Сохранённый `actor/grad_norm` | Норма градиента | optimizer/native aggregation | Runtime и native metric | Определение pre/postclip требует источника; не PG-only norm |
| Δ₁ | max(L)−mean(остальные 63) | токены | Отдельный batch/run/seed | 64 индивидуальные длины | Не агрегировать сначала seeds/steps |
| Δ₃ | mean(top3 L)−mean(остальные 61) | токены | То же | Те же длины | Не измерение длительности хвоста |
| Spearman ρ | Pearson corr между average ranks | −1…1 | 10 steps внутри run | Δ₁/Δ₃ и gen/TPS | Описательная связь зависимых шагов, не причинность |
| Completion tail | end последнего − end предпоследнего request | с | Batch | Целые ns, единый clock domain | Не kernel occupancy и не обязательно самый длинный по токенам ответ |
| Allocated GPU-hours | GPU_count×wall_s/3600 | GPU·ч | Измеренный интервал | Hardware + timer | Не умножать ещё на utilisation; вложенные интервалы не складывать |

Лимит 3000, наблюдаемая длина, finish_reason и native clip_ratio — разные поля. `stop_reason=null` не заменяется догадкой по длине. Для timestamps сначала выполняются целочисленные вычитания, затем деление на 10⁹.

Подробные схемы таблиц и ключи: `source_contract.md`. Единицы и точное определение каждого native поля закрепляются принятым кодом семейства, а не названием метрики.

## Связанные входы DSpark

| Файл в `data/dspark/` | Ключ и смысл |
|---|---|
| `runs.jsonl` | `run_id`, accepted PASS, checkpoint 0–450, seed, panel/hash, effective config SHA256, fresh optimizer/scheduler |
| `steps.jsonl` | `(run_id,local_step)`, native scalar names, batch histogram, speculative proposed/accepted/verify и интервалы |
| `responses.jsonl` | `(run_id,local_step,response_key)`, group key, stable question ID, reward, returned length, reasons, RLE mask, advantages в порядке валидных позиций |
| `probes.jsonl` | `(run_id,local_step)` с состоянием 0. Status, per-question NLL sums, KL по фиксированным позициям, probe SHA256 и wall |
| `pre_ess.jsonl` | `(run_id,local_step,policy_pair,level,view)`. Old/rollout token и sequence, один исходный батч |
| `rank_ess.jsonl` / `ppo_receipts.jsonl` | `(run_id,local_step,minibatch,optimizer_attempt,view[,rank])`. DP partials current/old token и accepted aggregate для проверки. Notebook пересчитывает global ESS |
| `optimizer_ranks.jsonl` | `(run_id,local_step,minibatch,optimizer_attempt,rank)`. Applied/skipped, preclip norm, диагностические времена по rank. Два rank outcomes сверяются и считаются одним attempt |
| `timers.jsonl` / `overhead.jsonl` | Прямые init, config и command wall receipts по run. Компоненты overhead по шагам и фазам |

RLE пары `[значение, повторения]` сохраняют padding mask, включая возможный пустой хвост `[0,0]`. `valid_advantage_rle` кодирует значения на валидных позициях. Сигнальные токены считаются по `A ≠ 0` на этой маске. Returned length рассчитывается отдельно из token IDs. Шаговый native `actor/pg_loss` проверен аудитом. Sidecar `scalars.pg_loss` содержит total objective.

Fixed-probe KL — full-vocab `KL(actor ‖ θ0)` при T=1, среднее по 128 одинаковым позициям в 32 сохранённых ответах. Response-only NLL — причинно сдвинутый `−Σ log p / 3888` в nats/token. Стартовые значения и локальные разности хранятся отдельно от native `actor/kl_loss`.

Old/rollout token использует `exp(logπ_old−logπ_rollout)` для каждого валидного токена, sequence — экспоненту суммы разностей по ответу. Current/old token использует `exp(logπ_current−logπ_old)` перед попыткой optimizer. Суммы по DP вычисляются отдельно внутри attempt: `N=ΣN_rank`, `log_sw=logsumexp(log_sw_rank)`, аналогично `log_sw2`. Затем `ESS=exp(2log_sw−log_sw2)` с ограничением до N для численного шума. Bounded log-weight ограничен [−20,20], raw без дополнительной обрезки. Bounded old/rollout — диагностический, current/old следует числовому bound native ratio. Отдельного applied-weight или current/old sequence ESS нет.

Probe0 вложен в initialization, probes1–10 — в recorded step wall. Вычитание этих значений не даёт профиль запуска без диагностик. Rank-local времена выполняются параллельно и не суммируются в командный бюджет.
