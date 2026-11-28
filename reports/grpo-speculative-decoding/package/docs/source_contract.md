# Контракт входных данных для единого notebook

Версия1. Нормализованные записи сохраняют единицы, исходные численные значения,
ключи и происхождение. Обработка форматов не должна вычислять готовые результаты
вместо notebook. Если SOL6.2 вернёт исходные per-run файлы, SOL1 адаптирует их к
этому контракту с сохраняемым скриптом; переименовывать исходный экспорт не требуется.

## Обязательные файлы

### `data/runs.csv`

Одна строка на выбранный run. Поля:
`run_id, family, method, checkpoint, seed, panel_id, checkpoint_key, status`.

`family` и количество:

| family | runs | шагов | ответов |
|---|---:|---:|---:|
| training_grpo200 | 1 | 200 |12800|
| training_grpo450 | 1 | 450 |28800|
| comparison_old |10|100|6400|
| comparison_new |18|180|11520|
| ar_repeats |15|150|9600|

45runs,1080steps,69120answers. Это выбранные серии, не полный список всех затрат.
Коды методов: `ar, dspark, deepspec, zlab, eagle3, ngram`.
`checkpoint` числовой:0/200/450; lineage задаёт `checkpoint_key`, например
`base_theta0`, `grpo200_theta200_old`, `grpo450_theta200_new`, `grpo450_theta450`.
Для long training `checkpoint=0` обозначает старт, а не номер текущего шага.
`status=PASS` должен быть привязан к принятому источнику, не вычислен из exit0.

### `data/steps.csv`

Одна логическая trainer-строка на `(run_id,step)`; не rank-local копии.
Metadata family/method/checkpoint добавляются notebook из runs, а не дублируются.

Обязательные столбцы:

`run_id, step, answers, response_tokens, timing_s/gen, timing_s/step,
critic/rewards/mean, actor/kl_loss, actor/grad_norm, actor/lr, actor/kl_coef,
e2e/mixed_group_fraction, e2e/has_reward_pg_signal,
rollout/spec_draft_tokens, rollout/spec_accepted_tokens, rollout/spec_verify_steps`.

Столбец может существовать с N/A, если измерение реально отсутствует, кроме
ключей/answers и gen/step, необходимых для выбранных сравнений. `response_tokens`
обязателен для всех430short-run steps. В long training его отсутствие не
восстанавливать из unrelated total throughput; допустим проверенный native counter
либо длина с сохранённым источником и правилами преобразования.
F1 требует KL/reward/grad_norm для всех450GRPO450steps.
Нулевые reward/counters сохранять нулями, отсутствие — пустым значением.

Дополнительные столбцы допустимы: old/ref/adv/update/sync/save timers,
`timing_s/step_with_checkpoint`, lengths/clip ratios, counter coverage/source.
Изменять значение `timing_s/step` на более широкий интервал молча нельзя.

### `data/responses.jsonl`

27520строк:6400old+11520new+9600AR. Обязательные поля:
`run_id, step, response_key, group_key, question_id, length, reward,
finish_reason, stop_reason`.

- `length` — len сохранённых итоговых response token IDs. Padding/EOS convention
  документируется. Если исходные IDs сокращены до length, сохранить скрипт,
  source hash и locator; в публичном комплекте будет воспроизводим анализ длин,
  а повторное извлечение из token IDs потребует исходного артефакта.
- Четыре ответа одной группы; устойчивый question_id включает source/split,
  dataset_index одного split не переносить на другой.
- Reward0/1 требуется для old/new. Если per-response AR reward не сохранён,
  допускается null: AR performance не восстанавливает его из batch mean.
- Если masks нужны для выбранного результата, сохранить valid-token counts/RLE
  и исходное определение. Returned tokens и loss-mask tokens не одно поле.
- `strict_parse_status` допускается только из сохранённого текста/pinned scorer:
  `strict_correct, parsed_wrong, strict_unparsed`; хранить алгоритм преобразования.
  Категории не восстанавливаются из reward0 в одиночку.
- Полные prompts, эталонные рассуждения и generated texts не нужны для F1–F6;
  при сокращении для old format-audit указать предел повторной проверки scorer.

### `data/requests.csv`

Для F6 достаточно192исходных запросов:3ARstarts×seed42×step8×64.
Поля: `run_id,step,response_key,start_ns,end_ns,clock_domain_id,reference_clock_domain_id`.

Timestamps — точные целые ns без промежуточного float. Можно вычесть общий
целочисленный origin внутри batch, документировав преобразование. Clock domain
ID может быть SHA256 канонического clock metadata; перед записью подтвердить,
что request иseries используют один domain. End>=start,64уникальныхresponsekeys.
Разные run имеют свои origins; их абсолютные монотонные времена не складываются.

### `data/timers.csv`

Поля: `run_id,kind,step,wall_s,verified,source_id,boundary`.
Kind: `initialization,command,checkpoint_save,fit_series` и другие явно названные.
Для run-level timer step пуст. Никаких summed-rank timers. `verified` — bool,
по умолчанию не true. Значение с неустановленными границами остаётся доступным
как receipt, но не входит в source-backed budget под другим названием.
Если timer не записан, строка с N/A допустима; причина обязательна в provenance.

### `data/settings.csv`

Одна строка на run. Как минимум `run_id,gpu_count`; остальные фактические поля
по доступным configs: runner, model/tokenizer/template IDs, T/top_p/top_k,
prompt/response caps,N/S,proposal budget,precision,offload,fresh/resume,LR/β,
hardware/runtime иsource ID. Не включать рабочие credentials и домашние пути.
Отсутствие config-поля не заменять default текущей версии библиотеки.

### Provenance и hashes

`data/provenance.json`: каждый выходной файл → logical source artifact/relative
path, SHA256, record locator/schema version, transform script/version и список
удалённых полей. Absolute server/Mac пути могут оставаться в приватном индексе
пользователя, публичному анализу они не нужны.

`data/manifest.sha256`: строгие хеши перенесённых входных файлов.
`data/release.json`: `status=COMPLETE_INPUTS` только после получения всех
обязательных записей; иначе `PARTIAL_INPUTS` и точный missing_sources.
Notebook независимо проверяет counts/joins и не доверяет флагу вместо проверок.

## Дополнительные уже согласованные материалы приложения

Для A6 нужны AR host samples/phase boundaries/clock metadata. Сохранять
наблюдённую VRAM отдельно от allocator peaks, GPU timeout — как пропуск.
Не реконструировать memory из masks. Для old format decomposition — pinned scorer
или сохранённые per-response parse fields с воспроизводимым извлечением.

Пятая диагностическая серия, model weights, binaries/replay, caches, SSH/config
secrets и полные unrelated logs сюда не входят.

## Уточнение по фактическому архиву Mac

Числа 12800 и 28800 в строках long training относятся к принятым native batch counters. Всего записано 69120 ответов по сумме counters. Файл индивидуальных ответов содержит ровно 27520 записей трёх коротких семейств, как указано в его разделе. Индивидуальные ответы long training в этом комплекте отсутствуют.

Source family `ar` отображается в `ar_repeats`. Original `trajectory_key` переносится в `response_key`. RLE маски хранит `width` и `one_intervals`, а `loss_mask_tokens` содержит число единиц в сохранённой маске. `length` рассчитывается независимо из массива response token IDs. `requests.csv` сохраняет исходные монотонные ns без сдвига. `timers.csv` содержит явный N/A для 15 AR command wall. `data/manifest.sha256` включает вспомогательные телеметрию, сведения о панелях и контекст интеграции.

## Расширение схемы v2

Указанные выше 45/1080/27520 относятся к базовым файлам. Диагностическая семья `dspark_diagnostics` записана в `data/dspark/` со своим `run_id` и отдельными таблицами. По фактическим records итог — 55 runs, 1180 native trainer steps, 75520 ответов по native counts и 33920 individual responses. F6 остаётся 192 запроса. DSpark не входит в AR mean/SD или центральные сравнения. [Схема DSpark](data_dictionary.md#связанные-входы-dspark)
