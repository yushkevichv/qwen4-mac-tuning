# Qwen 4 (35B-A3B) на Mac: движки, кэш, память и проверка настроек

> 🌐 **[English](README.md)** | **Русский** | ⚡ **[Локальный ИИ с нуля без каши (`Quickstart`)](LOCAL_AI_QUICKSTART.ru.md)**
>
> **Видео (RU + EN аудиодорожки):** [«Разогнал Qwen 4 на Mac в 2.4 раза и решил главные проблемы»](https://youtu.be/f8EtOxqPnBs) — [канал Vitaly Yushkevich | Modern SWE & AI](https://www.youtube.com/@yushkevichv_swe) *([Выпуск 1: Qwen 4 vs GPT-6](https://youtu.be/f-xJf9gOPDg))*.

---

## Быстрая матрица выбора под ваш Mac

| Память Mac | Что реально запускать | Что учитывать |
|---|---|---|
| **`48 GiB+`** | **`Splash 1.8.0`** (`UD-Q4_K_M` + Inco DFlash2, открытый `GGUF`), **`trymirai/uzu 0.7.13`** (`Mirai-M` 4-bit `0.21.0`, `Apache-2.0`) или **`oMLX 0.8.6rc1`** (`DFlash2`) | Бюджет инференса **`28 GiB`** держит до `120K` контекста рядом с IDE, Docker и браузером (`Splash` `24–25 GiB`, `uzu` `21–23 GiB`, `oMLX 0.8.6rc1` `27.0 GiB` `phys_footprint`). |
| **`24 GiB`** | **`Splash 1.8.0`** (`--max-memory 18G --kv-format int8` + Inco DFlash2) на `UD-Q2_K_XL` или `UD-IQ3_XXS` | Держится в **`16.0–17.0 GiB` `phys_footprint`** до `64K` (`119.5–130.0 tok/s`, **`3/3` Go+Laravel**, **`6/7` Dirty SQL**; требует закрыть лишние тяжёлые приложения). `LookAtMyQuant-14.7GB` держит `7/7` SQL, но раздувается до `19–25 GiB` с долгим prefill (`242.9–519.4 с`). |
| **`32 GiB`** | `Splash` (`--max-memory 20G–22G`), `Inkling-2-Mini-oQ4e-mtp` (`18–23 GiB` fp) | `UD-Q2_K_XL / UD-IQ3_XXS` уже дают быстрый `64K`; `Inkling-2-Mini` закрывает `8/8` простых задач, но проигрывает `Qwen 4` на сложных (`0/3` `Go Proxy`, `4/7` `Dirty SQL`). |
| **`16 GiB`** | Для `Qwen4-35B-A3B` памяти недостаточно (`22–26 GiB` `phys_footprint`) | Общие правила из этого гайда (выбор движка, фиксированный массив `tools` с 1-го шага, контроль `phys_footprint`) работают и для более компактных локальных моделей. |

**Три быстрых сценария (на `48 GiB+` Mac):**
1. **Пощупать за минуту:** `Ollama 0.40.21` с лимитом `OLLAMA_CONTEXT_LENGTH=40000` (`32K` влез в `28 GiB`, на `64K` процесс ушёл в `29–30 GiB` `phys_footprint`).
2. **Открытый `GGUF` и большие проекты до `120K–145K`:** `Splash 1.7.6` (`int8` KV по умолчанию, `~108–112 tok/s` на длинной генерации `2048` tok, `25.0 GiB` `phys_footprint`).
3. **Максимальная скорость на Apple Silicon:** `trymirai/uzu 0.7.11` (`~130–138 tok/s` на `2048` tok, `22–23 GiB` `phys_footprint`, собственный формат весов `Mirai-M` с лицензией пакета весов `Apache-2.0`; веса качать с HuggingFace через `hf_xet`, так как встроенный macOS-загрузчик обрывался по 15-минутному таймауту).

---

## Сводка замеров (6 движков, без смешивания серий и шкал RAM)

> **Важно про шкалы памяти:** `phys_footprint` (`top MEM`), `RSS`, `ollama ps` (`size_vram` без оверхеда `ollama runner`) и внутренние счётчики движка (`Splash engine_peak`) измеряют разные величины; `GiB` (двоичные) и `GB` (десятичные) также не смешиваются. Полные таблицы — в [`benchmarks/summary_tables.ru.md`](benchmarks/summary_tables.ru.md) ([English](benchmarks/summary_tables.md)).

### 1. Парная длинная генерация (`2048` выходных tok, `thinking=off`, `N=5`, `2026-12-08`)

| Связка | `2K` Cold TTFT / Decode | `32K` Cold TTFT / Decode | `64K` Cold TTFT / Decode | `120K` Cold TTFT / Decode | Память (точный показатель) |
|---|---|---|---|---|---|
| **`Ollama 0.40.21`** (`qwen4:latest`, `nvfp4`) | `2.15 с` / **`57.2 tok/s`** (`ctx=40K`) | `23.61 с` / **`57.3 tok/s`** (`ctx=40K`) | `50.22 с` / **`50.6 tok/s`** *(1 прогон → стоп `30.0 GiB > 28`)* | Пропущено (`>28 GiB` на `64K`) | `phys_footprint`: `26.0 → 28.0 → 30.0 GiB` |
| **`Splash 1.7.6`** (`UD-Q4_K_M` + DFlash2, `int8`, `all`) | `0.75 с` / **`108.5 tok/s`** | `17.64 с` / **`110.5 tok/s`** | `36.22 с` / **`112.1 tok/s`** | `71.30 с` / **`109.4 tok/s`** | `phys_footprint`: **`25.0 GiB`** (`2K–120K`) |
| **`trymirai/uzu 0.7.11`** (`Mirai-M` 4-bit, `Apache-2.0`) | `0.60 с` / **`130.8 tok/s`** | `10.14 с` / **`129.8 tok/s`** | `20.94 с` / **`137.5 tok/s`** | `39.61 с` / **`133.7 tok/s`** | `phys_footprint`: **`22.0–23.0 GiB`** (`RSS 5.3 GiB`) |

*Отделение максимумов скорости `uzu` по типу задачи:*
- **Устойчивая длинная генерация нового текста (`2048` tok, `thinking=off`, `N=5`):** медианы **`130–138 tok/s`**, пик **`148.96 tok/s`** (`120K_r4`).
- **Короткий JSON (`197` tok, `Exp 05`):** `212.2 tok/s`.
- **Редактура с большим копированием входа (`1207` tok, `text_edit_strict`):** `312.72 tok/s` (`7.49 tok/spec_pass`) — **не** скорость написания нового кода.
- **Короткий tool call (`16` tok):** клиентский всплеск `480.84 tok/s` — артефакт короткого буфера.

### 2. Все 6 движков (`Exp 02 / Exp 05`: короткий JSON `150–256` tok + `3` задачи Go+Laravel в `pi-high`)

| Движок | `2K` Decode (короткий) | `64K` TTFT / Decode | `120K` в бюджете `28 GiB` | 3 задачи Go+Laravel (`3/3 PASS`) |
|---|---:|---|---|---:|
| 1. `Ollama 0.40.21` (`qwen4:latest`) | `60.2 tok/s` (`26 GiB` `phys_footprint`) | `44.4 с` / `62.5 tok/s` (`29.0 GiB` fp > 28; `ollama ps` `24.92 GiB`) | Вышел за `28 GiB` уже на `64K` | **`152.9 с`** |
| 2. `llama.cpp b13056` (`UD-Q4_K_M`, `f16` KV) | `50.0–52.3 tok/s` | `72.5–95.4 с` / `36.8–45.3` *(в `N=5`: `none 40.1 / d2 59.8 / d4 47.3`)* | `158.2 с` (буферы KV+compute: `11.0 GiB` `f16` → `7.2 GiB` `q8_0`) | `101.0 с` |
| 3. `oMLX 0.8.5` (`oQ4e-mtp`, `bf16 → affine4`) | `85.3 tok/s` | `28.5 → 27.4 с` / `66.0 → 71.1 tok/s` (`26 GiB` fp) | **ABORT** на всех 4 режимах KV (внутренний memory guard `27.2 GB` ≈ `25.3 GiB`) | `102.0 с` |
| 4. `Strata Metal` (`Balanced 22.64 GB` + MTP `--spec 2`) | `87.7–92.8 tok/s` | `52.5 с` / `74.8 tok/s` | **PASS:** `97.5–111.0 с` · `76.9–81.3 tok/s` (`~23 GiB` total / `13 GiB` priv) | `112.7 с` |
| 5. `Splash 1.7.6` (`UD-Q4_K_M` + DFlash2, `int8`) | `149.0 tok/s` | `30.08 с` / `164.8 tok/s` (`24.93 GiB` `engine_peak`) | **PASS:** `60.0–68.9 с` · `124.9–148.7 tok/s` (`24.71–26.52 GiB` `engine_peak`) | **`77.8 с`** (`1.97×` к Ollama) |
| 6. `trymirai/uzu 0.7.11` (`Mirai-M` 4-bit) | `212.2 tok/s` (`197` tok, `21 GiB` fp) | `17.23 с` / `188.8 tok/s` (`22 GiB` fp) | **PASS:** `33.14 с` · `175.1 tok/s` (`23.0 GiB` fp) | **`63.0 с`** (`2.43×` к Ollama, **#1**) |

*На задаче `go/research-fix` (13-файловый Go-сервис с 3 багами и `go test -race`, `pi-high`, все `PASS`):* `Ollama` **`83.8 с`** → `Splash` **`41.4 с`** (`2.02×`) → `uzu` **`30.2 с`** (`2.77×`).

### 3. Ребенчмарк обновлённых движков (`2026-12-10`, `N=3` + Harbor `core_6` `single_run (N=1)`)

> Отдельный датированный срез после обновлений движков (`Splash 1.8.0`, `uzu 0.7.13`, `oMLX 0.8.6rc1`); базовая серия `2026-12-08 (N=5)` не перезаписывается. Клиентский `TTFT` и `TTFA` (`first_visible_s`) отслеживаются раздельно; пустые ответы `HTTP 200` и сбои по памяти остаются в знаменателе (`ok/attempts`).

| Связка (`2026-12-10`, `N=3`) | `2K` Cold TTFT / Decode | `32K` Cold TTFT / Decode | `64K` Cold TTFT / Decode | `120K` Cold TTFT / Decode | Память (точный показатель) |
|---|---|---|---|---|---|
| **`Splash 1.8.0`** (`UD-Q4_K_M` + Inco DFlash2, `int8`) | `0.76 с` / **`113.8 tok/s`** | `16.14 с` / **`120.2 tok/s`** | `29.89 с` / **`122.1 tok/s`** | `58.55 с` / **`116.4 tok/s`** | `24.0–25.0 GiB` fp (`engine_peak` `24.73 GiB`) |
| **`Splash 1.8.0`** (`UD-Q4_K_M` + Inco DFlash2, `nvfp4`) | — | — | `36.12 с` / **`109.7 tok/s`** | `69.25 с` / **`113.4 tok/s`** | `25.0 GiB` fp (`engine_peak` **`24.18 GiB`**) |
| **`trymirai/uzu 0.7.13`** (`Mirai-M` 4-bit, `0.21.0`) | `1.06 с` / **`112.9 tok/s`** | `10.26 с` / **`120.6 tok/s`** | `21.04 с` / **`127.9 tok/s`** | `40.91 с` / **`126.9 tok/s`** | `21.0–22.0 GiB` fp (`RSS 4.64–4.71 GiB`) |
| **`oMLX 0.8.6rc1`** (`oQ4e-mtp` + DFlash2, `bf16`) | `1.22 с` / **`80.8 tok/s`** | `14.73 с` / **`74.5 tok/s`** | `31.03 с` / **`72.6 tok/s`** | **PASS:** `91.07 с` / **`68.4 tok/s`** | `23.0 → 27.0 GiB` fp (`RSS 2.55–3.82 GiB`) |
| **`oMLX 0.8.6rc1`** (`oQ4e-mtp` + DFlash2, `affine4`) | — | — | `32.21 с` / **`70.7 tok/s`** | **PASS:** `85.39 с` / **`67.5 tok/s`** | `26.0 → 27.0 GiB` fp (`RSS 2.50–2.59 GiB`) |

- **3 задачи Go+Laravel (`pi --thinking high`) и Terminal-Bench 2.1 (`Harbor`, `core_6`, `pi --effort high`, `single_run (N=1)`):**
  - **`Splash 1.8.0` (`int8`):** `3/3` Go+Laravel (`82.3 с`, `25.0 GiB`); Harbor `core_6` **`4/6`** (мед. `agent_exec 88.7 с`; `1` таймаут `cobol-modernization`, `1` fail `cancel-async-tasks`).
  - **`trymirai/uzu 0.7.13` (`0.21.0`):** `3/3` Go+Laravel (`65.8 с`, `21.0 GiB`); Harbor `core_6` **`5/6`** (мед. `agent_exec 174.6 с`; `1` таймаут `cobol-modernization`; `0` событий `Reprefill` в Harbor).
  - **`oMLX 0.8.6rc1` (`DFlash2`):** `3/3` Go+Laravel (`101.5 с`, `24.0 GiB`); Harbor `core_6` **`4/6`** (мед. `agent_exec 183.1 с`; `2` таймаута `cobol-modernization` и `cancel-async-tasks`).
- **Главные находки аудита (`2026-12-10`):**
  - **`oMLX 0.8.6rc1` прошёл `120K` без `ABORT`:** `DFlash2` подтверждён в логах (`3/3`), а `adaptive_prefill_throttle` динамически дробил чанк prefill (`1827 → 928/1088` под потолок `28.00 GB`), так что оба режима (`bf16` и `affine4`) прошли `3/3` на `120K`.
  - **`uzu 0.7.13` (`backend 0.21.0`) — смена формата весов и Issue `#1411`:** слой 1 `ngram_embedding` сменился с `IntSpec` (`scales/weights/zero_points`) на `records` (старые веса от 08.12 не запускаются); на обрезанных по `max_tokens=2048` ответах `cached_tokens == 0` воспроизвёлся в **`3/12`** тёплых ходов (`64K_r3`, `120K_r1`, `120K_r3` `[e3f1b92e]` `"R"+"Lock"` → `"RL"+"ock"` со сбросом `126,732` tok), а в Harbor без обрезки по длине было **`0`** событий `Reprefill`.

### 4. Errata / Updates и границы применимости

- **Состав обновления `Splash 1.8.0` (`2026-12-10`):** вместе с бинарником `Splash 1.8.0` обновилась ревизия `unsloth/Qwen4-35B-A3B-GGUF` (`3260a77d6f04` против `85a51187d937`) и использован `incoai/Qwen4-35B-A3B-DFlash2` (`c5a9152602aa`).
- **Тесты границ применимости (`2026-12-11`):**
  - **`llama.cpp b13171` (Metal, `N=3`):** `2K` `2.85 с` / `59.3 tok/s`, `64K` `88.4 с` / `57.6 tok/s`, `120K` `182.4 с` / `51.3 tok/s` (`0.25–0.33 с` тёплый) — апстримные `#34164` / `#33007` заметного ускорения на Metal не дали.
  - **`Splash 1.8.0` удержание контекста (`32K–64K`, `int8` vs `bf16`, `none` vs `high`):** **`12/12` (`156/156` проверок PASS)**, жалоба на потерю начала контекста не воспроизвелась.
  - **`24 ГБ Mac` (`LookAtMyQuant-14.7GB` vs `Splash 1.8.0` low-bit):** `lamq 0.7.0` прошёл `3/3` Go+Laravel (`246.9 с`) и `7/7` SQL (`611.4 с`), но занял `19–25 GiB` fp (`242.9–519.4 с` cold prefill); `Splash 1.8.0` на `UD-Q2_K_XL / UD-IQ3_XXS` удержал **`16–17 GiB` fp**, `119.5–130.0 tok/s`, `3/3` Go+Laravel (`70.2–78.3 с`) и `6/7` Dirty SQL.
  - **Цена GUI (`LM Studio` `llama.cpp@2.86.1`, `N=3`):** `51.2–52.2 tok/s`, `3/3` Go+Laravel за **`151.5 с`** (`1.84×` медленнее `Splash 1.8.0`, `2.30×` медленнее `uzu 0.7.13`), `24.3–25.1 GiB RSS` + `5.6–11.0 GiB` fp; MLX отказался грузить `oQ4e-mtp` по guard-лимиту.
  - **Верхняя граница `48 ГБ Mac` (`kapitsa 0.2.45` + `Qwen3.8-Flash-Next 180B Q2_0`, `NI_EXPERT_CAP=0.75`, `--mem-budget 41.5`, `N=1`):** при `16.8 GB` доступной RAM движок урезал кэш экспертов до `10.94 GB` (`32%`), сдал `3/3` Go+Laravel за **`750.0 с`** и `6/7` Dirty SQL за **`1 286.9 с`** (`28.6–30.2 tok/s`, `15.97 TB` чтений с SSD, `20 GiB` fp / `11–12 GiB` RSS).
  - **Релиз `Basalt 0.7.2` (на нашем стенде M5 Pro не проверялся):** добавил `Qwen4-35B-A3B-MXFP8.basalt` наряду с `NVFP4` и ускорил decode с RAM-оффлоадом для `RTX 50`.
  - **Нативный контекст `Qwen4-35B-A3B`:** **`1M` (`1 048 576` токенов)**.

---

## Префиксный кэш в `uzu`, PR `#1398` / Issue `#1411` и ошибка клиента

1. **Обычные агентские диалоги в `uzu 0.7.11`:** в **`21`** проверенном завершённом продолжении из агентских сессий полных сбросов кэша **не было (`0/21`)**, тёплый TTFT — **`0.139–1.074 с`** (закрытый `<|im_end|>` позволяет быстрому пути `try_append` сохранить исходные token IDs).
2. **Обрезанные по лимиту длины ответы (`finish_reason=length`, `max_tokens=2048`):** защитный путь `uzu` заново рендерит и токенизирует историю. В **`7/20`** продолжений кэш полностью обнулился (`120K`: повторный prefill `39.8–40.2 с` против `0.30–0.51 с` при попадании):
   - **`5/7`** — шаблон срезал хвостовые пробелы/переносы (`OK\n\n` → `OK`);
   - **`2/7`** — при побайтно совпадающем тексте BPE изменил границы токенов (`"R"+"Lock"` → `"RL"+"ock"`, выбросив `126,717` токенов; и `VIP` `[53, 3191]` → `[95389]`).
3. **Upstream статус:**
   - **PR [`trymirai/uzu#1398`](https://github.com/trymirai/uzu/pull/1398)** (*Preserve cached token prefixes after truncated text replies*) — **закрыт без слияния** мейнтейнером `uuuvn` перед полной перепиской этого модуля (*«this entire code will be rewritten»*). На контрольном длинном диалоге (~`125K`, обрезанный `text-only` ответ) патч снизил TTFT продолжения с **`35.14 с` до `0.37 с`** (`0 → 124,779` токенов кэша), а весь 3-ходовый диалог — с **`70.08 с` до `42.15 с`** (`-39.9%`, ответы совпали). Граница: работает только для неизменного обрезанного `text-only` ответа; на задачах Go-прокси с reasoning общего ускорения не дал (время определяли рассуждения и повторные попытки).
   - **Issue [`trymirai/uzu#1411`](https://github.com/trymirai/uzu/issues/1411)** — **открыт**, содержит минимальное воспроизведение для новой архитектуры модуля.
   - **Практический совет сейчас:** в `uzu` оставляйте достаточный запас `max_tokens`, чтобы ответы не обрывались на полуслове.
4. **Антипаттерн клиента (`Splash`, `oMLX`, `llama.cpp`):** динамическое добавление массива `tools` только со 2-го хода сбрасывало **`99.5–100%`** префиксного кэша на всех трёх движках (`+60–160 с` повторного prefill на `120K`). Всегда передавайте стабильный список `tools` с первого шага.
5. **Независимое подтверждение сообщества ([Issue `#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1), `@ovudod74`, `Mac mini M6 32 GiB`):** на коротком кейсе `cut64` (64 выходных токена) оба режима `Mirai 0.7.14` сбрасывали кэш в **`0`** после `finish_reason=length` (против **`7 548`** после `stop`), тогда как оба режима `Splash 1.8.1` держали **`7 520`** в обоих случаях (на более длинных промптах проявлялось не всегда); изменение описания `tools` обнуляло кэш во всех четырёх конфигурациях.

---

## Три проверенные настройки (и советы, которые не подтвердились на `N=5`)

1. **`Splash --verify-rows all` vs `auto` (`N=5`, `2048` tok):** медианный прирост decode — **`+2.8%`** (`2K`), **`+3.5%`** (`32K`), **`+3.0%`** (`64K`), **`+10.2%`** (`120K`), при этом полное время запроса на `120K` в медиане стало на `~2%` дольше (`wall_ratio=1.019`). Флаг можно оставить, но обещанных по одиночным тестам `+17–43%` в повторах нет.
2. **`llama.cpp` (`b13056`):**
   - `-lzm auto` уже включён **по умолчанию** (читает нужные строки тензоров `PLE` с диска по требованию через `mmap`).
   - На `64K` (`N=5`) медианы decode: `none` **`40.10`** / `draft=2` **`59.81`** / `draft=4` **`47.32 tok/s`**. Начинайте с **`--spec-draft-n-max 2`** (абсолютный запрет `draft=4` из одиночного замера не подтвердился).
   - На `120K` добавляйте **`-ctk q8_0 -ctv q8_0`**: буферы KV+compute падают с **`11.00 GiB`** (`f16`, `53.07 tok/s`) до **`7.20 GiB`** (`-34.5%`, `53.63 tok/s`). В `Splash` `int8` KV уже включён по умолчанию.
3. **Свежий патч `MTP` от 7 декабря (`rev 252c8a4e`, `N=3`, `SHA256` сверен на копии `UD-Q4_K_M`):** на `2K` (`draft=2`) медианный парный прирост около **`+6%`** (`55.39 → 59.44 tok/s`, разброс `-2%..+11%`); на `64K` скорость осталась на месте (`63.45` vs `63.22 tok/s`) несмотря на рост acceptance с `69.3%` до `78.2%`; все `6/6` пар `draft=2` и `3/3` русских текста совпали **побайтно** (включая чужие языковые вставки).

---

## Русский текст и команды запуска

- **Команды запуска (5 проверенных рецептов):** [`run_recipes.sh`](run_recipes.sh) и [`run_recipes.ru.txt`](run_recipes.ru.txt) ([English](run_recipes.txt)).
- **Языковой адаптер `LPFchan v3.2` (`17.67 MiB`, `llama.cpp`, `MTP off`, `scale=1.0`):** на `5` проверенных русских текстах и документации смешение не устранил (`3/5` без адаптера, `4/5` с адаптером). Официальная карточка `Qwen 4` также предупреждает, что высокий `presence_penalty` может усиливать смешение языков.
- **Рабочий обход для готовых русских пояснений:** второй проход со строгим системным промптом и ручной проверкой `diff` — [`text_repair_recipe.ru.txt`](text_repair_recipe.ru.txt) ([English](text_repair_recipe.txt)). В тестах на `6` объяснениях обычная просьба «исправь язык» тихо превратила `10 000 центов` в `копейки` и перевела `event_id` / `account_id` / `amount_cents`; строгий промпт v2 сохранил проверяемые числа, валюту и имена полей в `6/6` (при этом фактические ошибки исходника он не исправляет).

---

## Чек-лист быстрой проверки после запуска (2 запроса подряд)

После старта любого движка из [`run_recipes.sh`](run_recipes.sh) выполните **два последовательных запроса** по одному проекту (с одинаковым системным промптом и списком `tools`):

- [ ] **Память в бюджете:** проверьте `phys_footprint` процесса (`top -pid <PID> -stats pid,command,mem,rsize` или Activity Monitor → Memory), а не только `ollama ps`. На `48 GiB` Mac ориентир — `<= 28 GiB` под инференс.
- [ ] **Префиксный кэш работает:** второй запрос по той же истории стартует за **`~0.2–1.0 с`** (а не заново перечитывает десятки секунд). В `uzu` убедитесь, что 1-й ответ завершился штатно (`finish_reason=stop`, а не `length`).
- [ ] **Русская редактура без подмен (если используете 2-й проход):** прогоните пояснение через промпт из [`text_repair_recipe.ru.txt`](text_repair_recipe.ru.txt) и проверьте `diff` — все числа, единицы (`центы`/`копейки`), поля API и отрицания должны остаться нетронутыми.

---

## Конфигурации сообщества (добавляется по замерам зрителей)

Напишите в комментариях под роликом ваш Mac или GPU, объём RAM/VRAM, движок, квант/формат и скорость `tok/s` (желательно с длиной контекста и проверкой качества) — проверенные связки добавим сюда.

| Железо / Чип | RAM / VRAM | Движок и настройки | Модель / квант | Контекст | Скорость (TTFT / Decode) | Память | Источник и оговорки |
|---|---:|---|---|---|---|---|---|
| MacBook Pro M5 Pro | `48 GiB` | `trymirai/uzu 0.7.11` | `Mirai-M` 4-bit (`Apache-2.0`) | `2K–120K` (`2048` tok) | `0.6–39.6 с` / `130–138 tok/s` | `22.0–23.0 GiB` `phys_footprint` | Стенд автора (`2026-12-08`, `N=5`) |
| MacBook Pro M5 Pro | `48 GiB` | `Splash 1.7.6` | `UD-Q4_K_M` + DFlash2 (`int8`) | `2K–120K` (`2048` tok) | `0.75–71.3 с` / `108–112 tok/s` | `25.0 GiB` `phys_footprint` | Стенд автора (`2026-12-08`, `N=5`) |
| MacBook Pro M5 Pro | `48 GiB` | `Ollama 0.40.21` | `qwen4:latest` (`nvfp4`) | `2K–32K` (`ctx=40K`) | `2.15–23.6 с` / `57 tok/s` | `26.0–28.0 GiB` `phys_footprint` | Стенд автора (`2026-12-08`, `N=5`) |
| NVIDIA RTX 4070 Ti (headless) | `12 GiB` VRAM | `llama.cpp` (`q8_0` KV, FA, `draft-mtp` `d=2`) | `Q5_K_M` | `49K` / `262K` | `10.8K` prefill `26.2→29.4 с` / `35.5→41.3` (`49K`), `31.7→36.5 tok/s` (`262K`, `+15–16%`) | `11.0–11.2 GiB` VRAM пик | Сообщество (`2026-12-10`, `N=5`, `100/100` проверок кода PASS) |
| NVIDIA RTX 4070 Ti (headless) | `12 GiB` VRAM | `Strata` CUDA vs `Ollama` (`Q4` / `Q5` / `UD-IQ4_XS`) | `UD-IQ4_XS`, `Q4`, `Q5` | Короткие (`N=5`), `110K` лог (`N=1`), асинхронный кэш (`18` тестов) | `110K` TTFT **`336.2 с → 19.4 с`** (`17.3×`); короткий decode **`36.8 → 166.1 tok/s`** (`4.5×`); с `thinking=high` (`max_tokens=8192`): `Strata` **`18/18`** (`44.6 с` `IQ4_XS`, `108.1 с` `Q4`, `130.1 с` `Q5`) против `Ollama` `0/18 → 17/18` (`182.6–247.2 с`, упёрлась в 6-мин лимит); на `Q5 off`: `Strata` `18/18` (`24.3 с`) vs `Ollama` `18/18` (`43.6 с`) | `12 GiB` VRAM (+ `Strata` грузит все 8 ядер CPU vs ~1.5 у `Ollama`) | Сообщество (`2026-12-10`); на `max_tokens=4096` ответ с `thinking=high` (`7 484` tok) обрывался, а `xhigh` (`17/18`) не обошёл `high` (`18/18`) |
| NVIDIA RTX 2060 | `6 ГБ` VRAM | `Strata Compact` | `Compact` | Короткие промпты | `~19.6 tok/s` | `6 ГБ` VRAM | Опыт сообщества (`2026-12-10`): при сильном сжатии `Compact` и в тесном VRAM (`6–10 ГБ`) на длинном контексте (до `~140K`) отмечались деградация, зацикливания и сбросы кэша |
| NVIDIA RTX 3070 + Ryzen 9 5950X ([`boolkin`](https://boolkin.github.io/Strata-bench-Qwen4/index.html)) | `8 ГБ` VRAM + `30.3 ГБ` RAM (`~24 ГБ` занято) | `Strata 0.2.28` (`strata-q4-lite 0.1.75.1`, `KV int8`, `MTP on`, `xhigh`) | `UD-IQ4_XS` (`native q4exp`) / `Compact` / `Balanced` | `64K` (39 прогонов / 6 HTML5-игр) | **`102.1 tok/s`** (`UD-IQ4_XS`, prefill до `2 669 t/s`, **`18/18` PASS**); `Compact`: `62.1 t/s` (`5/14` PASS, `363.2K` reasoning); `Balanced`: `30.2 t/s` (`6/7` PASS) | `8 ГБ` VRAM + `~24 ГБ` RAM | Отчёт сообщества (`boolkin`, воспроизводимый стенд `Ubuntu`, CUDA `13.2`): `UD-IQ4_XS` за `31.5 мин` vs `111.7 мин` у `Compact` (`4–5×` меньше холостых размышлений) |
| NVIDIA RTX 3060 + `32 ГБ` RAM | `12 ГБ` VRAM + `32 ГБ` RAM | `RustingStrata 1.7.0`, `KV Q8` | `UD-Q4_K_XL` | `240K` | `41 tok/s` (cold prefill `622 t/s`) | `12 ГБ` VRAM + `32 ГБ` RAM | Отчёт сообщества (`@pashkov.nn`, `2026-12-11`, цифры автора комментария) |
| NVIDIA RTX 5070 Ti + `32 ГБ` RAM | `16 ГБ` VRAM + `32 ГБ` RAM | `Strata 0.2.2.9` + `dflash 2` | `UD-Q4_XS` | `512K` | `160–180 tok/s` (просадка до `130 tok/s`) | `16 ГБ` VRAM + `32 ГБ` RAM | Отчёт сообщества (`@underwood_and_glass`, `2026-12-11`, цифры автора комментария) |
| AMD RX 7900 XTX + `32 ГБ` RAM | `24 ГБ` VRAM + `32 ГБ` RAM | Свой движок vs `Ollama` | `Qwen 4` | — | **`107–115 tok/s`** (против `45–60 tok/s` в `Ollama`) | `24 ГБ` VRAM + `32 ГБ` RAM | Отчёт сообщества (`@alex_shemor`, `2026-12-11`, цифры автора комментария) |
| AMD Strix Halo (Windows) | Unified / APU | `Unsloth Studio ROCm` | `Q8` | — | `~40 tok/s` | — | Отчёт сообщества (`@bali.ilya`, `2026-12-11`, цифры автора комментария) |
| NVIDIA `2× RTX 3090` | `2× 24 ГБ` VRAM | `vLLM FP8 + MTP-1` (`PLE FP8` в RAM) | `Qwen 4 FP8` | — | **`160 tok/s`** / `6 000 t/s` prefill | `2× 24 ГБ` VRAM + RAM | Отчёт сообщества (`@250.aslan`, `2026-12-11`, цифры автора комментария) |
| Apple MacBook Pro M4 Max | — | `trymirai/uzu` | `Qwen 4` | — | `0.23 с` TTFT (`1 148.35 t/s` prefill) / **`160.56 tok/s`** | — | Отчёт сообщества (`@sabahzinnur`, `2026-12-11`, цифры автора комментария) |
| Apple MacBook Pro 16" M2 Max (38 GPU) | `64 ГБ` Unified | `Strata` / `llama.cpp` | `Strata Ultra 256K` / `Qwen3.8-Flash-Next IQ3_S` | — | средн. **`57 tok/s`** (`40–80 tok/s`, `Strata Ultra 256K`); `44.5 tok/s` (`Qwen3.8 IQ3_S`) | `64 ГБ` Unified | Отчёт сообщества (`@SergRefraction`, `2026-12-10`, цифры автора комментария) |
| Apple MacBook Pro 16" M3 Max | `36 ГБ` Unified | `Ollama` / `LM Studio` (`MLX`) | `qwen4-35b-a3b-nvfp4` | — | **`57 tok/s`** | `36 ГБ` Unified | Отчёт сообщества (`@vitaly-f`, `2026-12-12`, цифры автора комментария) |
| NVIDIA RTX 5060 + Ryzen 7 5700X | `8 ГБ` VRAM + `32 ГБ` DDR4 | `PolyStrata` | `Qwen 4` | — | **`60–90 tok/s`** в боевом кодинге (пик **`126 tok/s`**) | `8 ГБ` VRAM + `32 ГБ` DDR4 | Отчёт сообщества (`@yogiri_ru`, `2026-12-13`, цифры автора комментария) |
| NVIDIA RTX 3090 + `64 ГБ` DDR4 | `24 ГБ` VRAM + `64 ГБ` DDR4 | `Strata` | `Qwen 4` (`Q3`) | — | **`200+ tok/s`** | `24 ГБ` VRAM + `64 ГБ` DDR4 | Отчёт сообщества (`@pavelandreev_`, `2026-12-13`, цифры автора комментария) |
| NVIDIA RTX 5080 + Ryzen 9 9950X3D | `16 ГБ` VRAM + `64 ГБ` DDR5 | `Basalt` (Blackwell) | `Qwen 4` | — | средн. **`260–360 tok/s`** (пик до **`560 tok/s`**) | `16 ГБ` VRAM + `64 ГБ` DDR5 | Отчёт сообщества (`@ForwardGT`, `2026-12-14`, цифры автора комментария) |
| Apple MacBook Air M5 | `24 ГБ` Unified | `Splash 1.8.0` + `Hermes 1.0.3` (дефолт) | `nokeepai/Qwen4-35B-A3B-Unbound-GGUF:IQ3_XXS` | `256K` | **`45–66 tok/s`** (проседает по мере заполнения контекста; ранее в `Magnitude + zcode` на `512K`: `19 tok/s`) | `24 ГБ` Unified | Отчёт сообщества (`@VitaliyHAN`, `2026-12-14`, цифры автора комментария) |
| Apple MacBook Pro M3 Pro | `36 ГБ` Unified | `oMLX 0.8.6rc2` (`Use external engine: Splash`) | `Qwen4-35B-A3B-oQ4e-mtp` | `64K` | `2.50 с` TTFT / средн. **`50.1 tok/s`** (`cache 87.9%` / `8 567` tok; всего `12 254` tok за `51.3 с`) | `36 ГБ` Unified | Отчёт сообщества (`@nikaberidze6129`, `2026-12-15`, цифры автора комментария) |
| Apple Mac mini M6 (12 GPU) + внешн. NVMe `2 ТБ` (`OWC Express 1M2 40G`) | `32 ГБ` Unified | `Mirai 0.7.14` vs `Splash 1.8.1` (`temp=0`, `seed=8317`, `reasoning=off`, единый промпт `128K`) | `Mirai-M` (`DFlash` / `AR`) vs `UD-IQ4_XS` + `DFlash2` (`NVFP4` / `INT8` KV) | `128K` (`130 681` вход / `160` выход, холодный) | `Mirai DFlash`: `57.36 с` TTFT (`2 289.5 t/s`) / **`64.2 tok/s`** (`AR`: `57.08 с` / **`46.2 tok/s`**); `Splash NVFP4`: `96.28 с` (`1 357.5 t/s`) / **`59.1 tok/s`** (`INT8`: `99.18 с` / **`60.8 tok/s`**) | `32 ГБ` Unified | Сообщество ([`#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1), `@ovudod74` / `@oleg7412`, `2026-12-15`, `N=1`, [отчёт](benchmarks/community/Qwen4-M6-32GB/REPORT.ru.md)): сравнение стеков (разные пакеты весов/черновиков/кэша); в `Mirai` на `cut64` кэш упал в `0` после `length` |
| Apple Mac mini M6 (12 GPU) + внешн. NVMe `2 ТБ` (`OWC Express 1M2 40G`) | `32 ГБ` Unified | `Splash 1.8.1`, профиль `SL` (`25G` RAM / `12G` disk KV / лимит записи `64G`, `NVFP4` KV, `--language-only`, `--persistent-cache`) | `Qwen4-35B-A3B UD-IQ4_XS` + `DFlash2` | **Макс. полный tool-тест:** `512K` · **Cached max:** `1 048 150` (`1 048 127` вход: `786 208` из кэша + `261 919` новых, `23` выход; **не холодный**) | 7-шаговый tool-тест на `512K` **`7/7 PASS`** (первый TTFT `459.34 с`, всего `463.92 с`); расширение до `1M`: TTFT `361.72 с` (проверка 3 кодов ок; длинная генерация не проверялась); восст. `130 848` tok с диска: `0.603 с` TTFT | Бюджет `25G` + внешн. NVMe (`PLE` и persistent KV на диске) | Сообщество ([`#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1), `@ovudod74` / `@oleg7412`, `2026-12-15`, `N=1`, [отчёт](benchmarks/community/Qwen4-M6-32GB/REPORT.ru.md)): отдельный прогон от `SG` ниже; полный tool-тест выше `512K` не запускался |
| Apple Mac mini M6 (12 GPU) + внешн. NVMe `2 ТБ` (`OWC Express 1M2 40G`) | `32 ГБ` Unified | `Splash 1.8.1`, профиль `SG` (`26G` RAM / `14G` disk KV / лимит записи `96G`, `NVFP4` KV, `--language-only`, `--persistent-cache`) | `Qwen4-35B-A3B UD-IQ4_XS` + `DFlash2` | **Непрерывный рост:** `225 → 1 037 801` tok (`28` добавлений, text-only) | Медиана decode по 3 пробам (`N=1` каждая): **`61.8`** (`256K`), **`66.7`** (`512K`), **`62.4`** (`768K`), **`52.5 tok/s`** (`992K`); `+16K` TTFT `14.20 / 17.35 / 21.18 / 23.96 с`; prefix cache `28/28`, маркеры `27/28` (`12/12` проб) | Пик `26.24 GiB` group fp (`Swap 0`, `Normal`); запись `21.22 MiB` внут. SSD / `11.85 GiB` внешн. NVMe | Сообщество ([`#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1), `@ovudod74` / `@oleg7412`, `2026-12-15`, `N=1`, [отчёт](benchmarks/community/Qwen4-M6-32GB/REPORT.ru.md)): активное чтение KV с диска `0` (`≤512K`), `6.50 GiB` (`768K`), `14.26 GiB` (`992K` `+16K`), `4.81 GiB` на `+1K` возле `1M`; ориентир автора — `256–512K` (`768K` выборочно) |
| *Ваша связка* | *...* | *...* | *...* | *...* | *...* | *...* | *Из комментариев* |

---

## Структура репозитория

```text
├── README.md                      # English main guide, Mac matrix, cache audit & checklist
├── README.ru.md                   # Русская шпаргалка, матрица Mac, выводы по кэшу и чек-лист
├── LOCAL_AI_QUICKSTART.md         # Evergreen 3-layer local AI guide (English)
├── LOCAL_AI_QUICKSTART.ru.md      # Вечнозелёный старт «Локальный ИИ с нуля без каши» (RU)
├── run_recipes.sh                 # Исполняемый скрипт запуска (uzu / splash / omlx / llama / ollama)
├── run_recipes.txt                # 5 verified launch commands (English)
├── run_recipes.ru.txt             # 5 проверенных команд запуска с плейсхолдерами путей (RU)
├── text_repair_recipe.txt         # Strict v2 second-pass repair prompt + diff example (English)
├── text_repair_recipe.ru.txt      # Строгий v2-промпт 2-го прохода для русского + diff-пример (RU)
├── benchmarks/
│   ├── summary_tables.md          # Full benchmark tables (English)
│   ├── summary_tables.ru.md       # Полные таблицы: 6 движков, KV, Smart Zone 145.5K, N=5 (RU)
│   └── community/
│       └── Qwen4-M6-32GB/         # Архив из Issue #1 без изменений (@ovudod74): EN/RU, 164 вызова CSV, verify.py
└── LICENSE                        # MIT
```

---

## Журнал изменений (Changelog)

- **`2026-12-15` — v1.11 (архив из Issue `#1` и разделение строк Mac mini M6 `32 ГБ`):**
  - Добавлен полный пакет материалов `@ovudod74` / `@oleg7412` без изменений в [`benchmarks/community/Qwen4-M6-32GB/`](benchmarks/community/Qwen4-M6-32GB/REPORT.ru.md) (отчёты EN/RU, CSV на 164 вызова, телеметрия, `SHA256SUMS.txt` проверен через `python3 -IB scripts/verify.py`; из [Issue `#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1)).
  - Одна строка M6 из `v1.10` разбита на три отдельных `N=1` прогона (`128K` `Mirai 0.7.14` vs `Splash 1.8.1`, `SL` `25G` и `SG` `26G`), чтобы `cached max`, `continuous growth` и `макс. полный tool-тест` не смешивались, а `1M` был явно помечен как частично кэшированный (не холодный).
  - В раздел про префиксный кэш добавлена ссылка на независимое подтверждение (`Mirai 0.7.14` на `cut64` сбрасывает кэш в `0` после `length`, смена `tools` обнуляет кэш во всех 4 стеках).
- **`2026-12-15` — v1.10 (отчёт сообщества по Mac mini M6 32 ГБ + внешний NVMe до `1M` контекста):**
  - Добавлен замер `@oleg7412`: `Mac mini M6 32 ГБ` + `OWC Express 1M2 40G` (`2 ТБ` NVMe), `Splash 1.8.1` (`NVFP4` KV, text-only, `26 GiB` под движок, persistent cache на внешнем NVMe), `Qwen4-35B-A3B UD-IQ4_XS + DFlash2` — до `1 048 150` tok (`66.7 tok/s` на `512K`, `62.4` на `768K`, `52.5` на `992K`, `7/7 PASS` 7-шаговый агентный тест на `512K`, `0.603 с` TTFT при восстановлении `130 848` tok, `Swap 0`, запись `21.22 MiB` на внутренний SSD / `11.85 GiB` на внешний NVMe).
- **`2026-12-15` — v1.9 (отчёт сообщества по M3 Pro 36 ГБ на `oMLX 0.8.6rc2` + `Splash`):**
  - Добавлен замер `@nikaberidze6129`: `M3 Pro 36 ГБ`, `oMLX 0.8.6rc2` (`Use external engine: Splash`), `Qwen4-35B-A3B-oQ4e-mtp`, `64K` (`50.1 tok/s` средн., `2.50 с` TTFT, `87.9%` кэша).
- **`2026-12-14` — v1.8 (отчёт сообщества по 24 ГБ MacBook Air M5):**
  - Добавлен замер `@VitaliyHAN`: `MacBook Air M5 24 ГБ` на `Splash 1.8.0 + Hermes 1.0.3` с `nokeepai/Qwen4-35B-A3B-Unbound-GGUF:IQ3_XXS` (`256K` контекст, `45–66 tok/s`).
- **`2026-12-14` — v1.7 (отчёт сообщества по RTX 5080 / Basalt):**
  - Добавлен замер `@ForwardGT`: `NVIDIA RTX 5080 16 ГБ + Ryzen 9 9950X3D + 64 ГБ DDR5` на `Basalt` (`260–360 tok/s` в среднем, пик до `560 tok/s`).
- **`2026-12-13` — v1.6 (обновление замеров сообщества по Mac и GPU):**
  - Добавлены 5 отчётов из комментариев на YouTube: `M4 Max` (`uzu`, `160.56 tok/s`), `M2 Max 64 ГБ` (`Strata Ultra 256K`, средн. `57 tok/s`), `M3 Max 36 ГБ` (`qwen4-35b-a3b-nvfp4`, `57 tok/s`), `RTX 5060 8 ГБ + Ryzen 7 5700X` (`PolyStrata`, `60–90 tok/s`, пик `126 tok/s`) и `RTX 3090 + 64 ГБ DDR4` (`Strata Q3`, `200+ tok/s`).
- **`2026-12-11` — v1.5 (тесты границ A–D + вечнозелёный Quickstart + комьюнити GPU):**
  - Добавлены доп-тесты на `M5 Pro 48 GiB`: `24 ГБ Mac` (`LookAtMyQuant-14.7GB` в `lamq 0.7.0` vs `Splash 1.8.0` `UD-Q2_K_XL / UD-IQ3_XXS`), GUI (`LM Studio` `llama.cpp@2.86.1`), `kapitsa 0.2.45` (`Qwen3.8-Flash-Next Q2_0`), контрольный `llama.cpp b13171` Metal и проверка контекста `Splash 1.8.0` (`12/12` = `156/156` PASS).
  - Добавлен кейс `boolkin` (`RTX 3070 8 ГБ`) и 5 отчётов сообщества по GPU (`RTX 3060 / 5070 Ti / 2×3090`, `RX 7900 XTX`, `AMD Strix Halo`), а также вечнозелёные инструкции [`LOCAL_AI_QUICKSTART.ru.md`](LOCAL_AI_QUICKSTART.ru.md) и [`LOCAL_AI_QUICKSTART.md`](LOCAL_AI_QUICKSTART.md).
- **`2026-12-10` — v1.4 (ребенчмарк `Splash 1.8.0`, `uzu 0.7.13`, `oMLX 0.8.6rc1` `N=3` + Harbor `core_6` `single_run (N=1)`):**
  - Добавлен датированный срез `2026-12-10 (N=3)` без изменения базы `2026-12-08 (N=5)`: `oMLX 0.8.6rc1` (`DFlash2` + `adaptive_prefill_throttle`) прошёл `120K` (`3/3` в `bf16` и `affine4`), `Splash 1.8.0` (`GGUF rev 3260a77d6f04` + `Inco DFlash2`) показал `113.8–122.1 tok/s` (`int8`) и `24.18 GiB` `engine_peak` (`nvfp4`), а `uzu 0.7.13` (веса `0.21.0` `records`) удержал `112.9–127.9 tok/s` (`21–22 GiB` fp) с воспроизведением `3/12` `Reprefill` на обрезанных ответах (`0` в Harbor).
  - Добавлен срез Terminal-Bench 2.1 `core_6` (`pi --effort high`, `single_run (N=1)`): `Splash 1.8.0` `4/6`, `uzu 0.7.13` `5/6`, `oMLX 0.8.6rc1` `4/6`.
  - Добавлен блок `Errata / Updates` (`llama.cpp b13156` против базового `b13056`, опыт сообщества `RTX 2060 6 ГБ` `Strata Compact`, релизы `Basalt 0.7.2` и `LookAtMyQuant v0.6.2 / v0.7.0`).
- **`2026-12-10` — v1.3 (дополнение по RTX 4070 Ti: `thinking=high` + `max_tokens=8192` и парный замер `Q4`/`Q5`):**
  - Обновлена строка сообщества по `RTX 4070 Ti 12 GiB`: после включения `thinking=high` и поднятия лимита до `max_tokens=8192` (первоначальные `15/18` объяснились `thinking=off` и обрывом `7 484`-токенового ответа на лимите `4 096`) `Strata` взяла **`18/18`** на `UD-IQ4_XS` (`44.6 с`), `Q4` (`108.1 с`) и `Q5` (`130.1 с`) — примерно в `~2×` быстрее `Ollama` на тех же квантах (`182.6–247.2 с`, `0/18 → 17/18`) за счёт равномерной загрузки всех 8 ядер CPU под оффлоад. `xhigh` (`17/18`) снова не обошёл `high` (`18/18`).
- **`2026-12-10` — v1.2 (первые замеры сообщества на NVIDIA GPU):**
  - В таблицу конфигураций сообщества добавлены живые замеры на `headless RTX 4070 Ti (12 GiB VRAM)`: `llama.cpp` (`Q5_K_M`, `q8_0` KV, `draft=2`, `+15–16%` до `262K` контекста, `100/100` проверок кода) и сравнение `Strata` CUDA (`UD-IQ4_XS`) против `Ollama` (`Q5_K_M`) — ускорение короткой генерации в `4.5×` (`36.8 → 166.1 tok/s`) и чтение `110K` лога в `17.3×` (`336.2 с → 19.4 с`) с честной оговоркой по качеству сжатого `UD-IQ4_XS` (`15/18` vs `18/18`).
- **`2026-12-09` — v1.1 (двуязычная версия EN/RU):**
  - В корень репозитория вынесена полная английская документация (`README.md`, `benchmarks/summary_tables.md`, `run_recipes.txt`, `text_repair_recipe.txt`), а русская версия сохранена в файлах `*.ru.*` с переключателем в шапке.
- **`2026-12-09` — v1.0 (релиз к Выпуску Б1):**
  - Добавлены 4 проверенные стартовые команды (`trymirai/uzu 0.7.11`, `Splash 1.7.6`, `llama.cpp b13056`, `Ollama 0.40.21`).
  - Опубликованы полные таблицы замеров (`rebenchmark-2026-12-08` `N=5` `2048` tok + историческая сводка 6 движков `Exp 02 / Exp 05`), разбор префиксного кэша `uzu` со статусом закрытого PR `#1398` и открытого Issue `#1411`, проверки KV / Smart Zone `145.5K` / MTP от `07.12` / `LPFchan v3.2` / `Inkling-2-Mini` / `Loop4-HC` / `Strata Metal 0.1.75.2`.
  - Добавлен проверенный v2-промпт редактуры русского текста (`text_repair_recipe.txt`) с примером бага v1 («центы → копейки») и чистым `diff` v2.

---

**Канал:** [Vitaly Yushkevich | Modern SWE & AI](https://www.youtube.com/@yushkevichv_swe) · **Лицензия:** [MIT](LICENSE)
