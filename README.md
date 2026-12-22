# Qwen 4 (35B-A3B) on Mac: Engines, Prefix Cache, Memory & Tuning Checks

> 🌐 **English** | **[Русский](README.ru.md)** | ⚡ **[Local AI From Scratch Without Bloat (`Quickstart`)](LOCAL_AI_QUICKSTART.md)**
>
> **Watch the videos (EN & RU audio tracks):** [I Tested 6 Custom Qwen 4 Builds Against the Original](https://youtu.be/Aqkw879y4JE) · [I Made Qwen 4 2.4x Faster on Mac & Fixed Its Biggest Issues](https://youtu.be/f8EtOxqPnBs) — [Vitaly Yushkevich | Modern SWE & AI](https://www.youtube.com/@yushkevichv_swe) *([Episode 1: Free Qwen 4 vs GPT-6](https://youtu.be/f-xJf9gOPDg))*.

Reproducible launch recipes, 6-engine benchmarks (`Ollama`, `llama.cpp`, `oMLX`, `Strata Metal`, `Splash`, `trymirai/uzu`), prefix-cache audit notes (`trymirai/uzu` PR [#1398](https://github.com/trymirai/uzu/pull/1398) closed before module rewrite + open Issue [#1411](https://github.com/trymirai/uzu/issues/1411)), `N=5` tuning checks, and a strict second-pass Russian text repair prompt for local `Qwen4-35B-A3B` on Apple Silicon (`MacBook Pro M5 Pro, 48 GiB`, `28 GiB` inference budget).

---

## Quick Selection Matrix by Mac Memory

| Mac Memory | What Actually Runs Well | Key Caveats |
|---|---|---|
| **`48 GiB+`** | **`Splash 1.9.0`** (`UD-Q4_K_M` or native `Jundot/Qwen4-35B-A3B-oQ3h-mtp` + Inco DFlash2), **`trymirai/uzu 0.7.13`** (`Mirai-M` 4-bit `0.21.0`, `Apache-2.0`), or **`oMLX 0.8.6rc2` / `0.8.7+`** (`oQ4e`/`oQ3h` + `DFlash2`, benchmarked on `0.8.6rc2`) | A **`28 GiB`** inference budget holds up to `120K` context alongside IDE, Docker, and browser: `Splash 1.9.0` Stock `25.0 GiB` (`24.0 GiB` with `--state-format bf16`), **`Splash 1.9.0 + oQ3h` only `20.0 GiB`** (`118–134 tok/s`), `uzu` `21–23 GiB`, `oMLX 0.8.6rc2` `20–25 GiB` (`oQ3h`) / `27 GiB` (`oQ4e`). |
| **`24 GiB`** | **`Splash 1.9.0`** (`--kv-format int8` + Inco DFlash2) with **`ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF:IQ3_XXS`** (`18.0 GiB` fp @ `160K`, coding agents only) or **`Jundot/Qwen4-35B-A3B-oQ3h-mtp`** (`--max-memory 18G --max-context 70K`) or `UD-Q2_K_XL` / `UD-IQ3_XXS` | **`ISTA GSQ-RCO-IQ3_XXS`** (+ cached `IQ4_NL PLE`) fits `160K` inside **`18.0 GiB` fp** at **`173.5 / 150.5 tok/s`** (`4/6` Harbor, `7/7` Dirty SQL), but leaks `6` CJK in Russian and fails raw 1-shot (`0/10` Proxy). **`oQ3h`** under `--max-memory 18G` streams `19%` of experts from SSD (`17.0–18.0 GiB` fp through `64K`, `101.5–106.7 tok/s`, `20/20` `PLAN.md`). Alternative `UD-Q2_K_XL` / `UD-IQ3_XXS`: `16.0–17.0 GiB` fp (`119.5–130.0 tok/s`). Close heavy background apps. |
| **`32 GiB`** | **`Splash 1.9.0`** + **`oQ3h`** (`20.0 GiB` fp through `120K`, `118–134 tok/s`) or `UD-Q2_K_XL` / `UD-IQ3_XXS` (`--max-memory 20G–22G`), or `oMLX` `oQ3h` | On a `32 GiB` Mac, `Splash 1.9.0 + oQ3h` fits `120K` inside **`20.0 GiB` fp** (`2.18×` faster than `oMLX 0.8.6rc2` at `120K`); `Inkling-2-Mini` passes `8/8` simple tasks, but trails `Qwen 4` on hard work (`0/3` `Go Proxy`, `4/7` `Dirty SQL`). |
| **`16 GiB`** | Not enough memory for `Qwen4-35B-A3B` (`17–26 GiB` `phys_footprint`) | The operational rules in this guide (engine selection, fixed `tools` array from turn 1, tracking `phys_footprint`) still apply to smaller local models. |

**Three quick paths (on a `48 GiB+` Mac):**
1. **Try it in 1 minute:** `Ollama 0.40.21` capped with `OLLAMA_CONTEXT_LENGTH=40000` (`32K` stayed inside `28 GiB`, while `64K` pushed the process to `29–30 GiB` `phys_footprint`).
2. **Open `GGUF` or 3-bit `oQ3h` & large codebases up to `120K–145K`:** **`Splash 1.9.0`** (`int8` KV by default): Stock `UD-Q4_K_M` (`112–119 tok/s` prose / **`156.2 tok/s`** pure Go coding, `59.6 s` cold `120K` prefill, `24–25 GiB` fp) or native `oQ3h` (**`118–134 tok/s`** in **`20.0 GiB`** fp). Compatible with `CreeJee Swift Multilingual-Fix` (`123–128 tok/s`, `0` CJK / `0` hybrids in Russian).
3. **Top raw speed on Apple Silicon:** `trymirai/uzu 0.7.13` (`113–128 tok/s` in `12-10 N=3`, `130–138 tok/s` in `12-08 N=5`, `21–23 GiB` `phys_footprint`, custom `Mirai-M` weights package licensed `Apache-2.0`; download weights from HuggingFace via `hf_xet`).

---

## All-Builds Summary Table (EP08 + Follow-Up Checks)

> Single comparison matrix requested after [Episode 08](https://youtu.be/Aqkw879y4JE) — includes Stock + all 6 builds from the video plus **`2026-12-22` (`Exp 11`) follow-ups** on `ukisai/Swift` at `reasoning_effort=xhigh` and `ISTA GSQ-RCO-IQ3_XXS` (`3.25 bpw`). All tested builds are **`Apache-2.0`** (commercial use permitted). Engineering, SQL, Russian prose, and `Harbor core6` checks are **`single_run (N=1)`** on the same `MacBook Pro M5 Pro 48 GiB`; full per-task logs and commands are in [`benchmarks/summary_tables.md`](benchmarks/summary_tables.md).

| Build / Quant (`Apache-2.0`) | Best Measured Speed & Memory (`M5 Pro`) | 1-shot `Go Proxy` | `pi` 3 tasks (`hi`) | `Dirty SQL` (7Q) | `PLAN.md` (`Proxy` / `Cancel`) | `Harbor core6` | RU Prose (`5` prompts) | Takeaway |
|---|---|---|---|---|---|---|---|---|
| **[Stock `UD-Q4_K_M`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)** | **`Splash 1.9.0`:** `112–119 tok/s` (`156` Go), `25.0 GiB` fp<br>`llama.cpp`: `64–66 tok/s`, `24–25 GiB` RSS | `lo`: **`10/10`** (`88 s`)<br>`hi`: `0/10` | `3/3` (`141.3 s`; `Splash lo`: `63.8 s`) | `5/7` (`298 s`) | **`lo`: `10/10` / `10/10`** (`Splash`: `184.7 s`) | **`4/6`** (`1,095 s`, `62.4K` tok) | `4/5` fl., `0` CJK, `1` hyb. | **Default choice for coding** on `48 GiB+` (`Splash 1.9.0`, start on `low` with a plan) |
| **[Fable-5 Distill](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF)** (`Q4_K_M`) | `llama.cpp`: `76 / 72 tok/s`<br>`Splash`: **NO** | `0/10` / `0/10` (`0%` think) | `3/3` (**`67.1 s`**) | `5/7` (`193 s`) | `9/10` (RACE) / `10/10` | `2/6` (`995 s`) | `3/5` fl., **`5` CJK**, `1` hyb. | Fast on tiny edits; stalls or fabricates on harder debugging (`0/10` SQLite rows) |
| **[TableFree](https://huggingface.co/gr0010/Qwen4-35B-A3B-TableFree-GGUF)** (`Q4_K_XL`, no PLE) | `llama.cpp`: **`78 / 73 tok/s`**<br>`Splash`: **NO** | `0/10` / `0/10` | `3/3` (`266.0 s`) | `5/7` (`441 s`) | — | — | `2/5` fl., `2` CJK, `1` hyb. | Single file without PLE, highest `llama.cpp` `tok/s`, but loops and finishes slowest |
| **[ukisai/Swift](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF)** (`Q4_K_M`) + **`xhigh` check (`12-22`)** | `llama.cpp`: `67 / 61 tok/s`<br>`Splash 1.8.0`: `110 tok/s` | `hi`: `1/10` · `lo`: `0/10`<br>**`xhigh`: `10/10`** (`341 s`, `21.8K`t) / **`0/10`** (UkisAI `t=1.0`) | `3/3` (`114.2 s`) | **`7/7`** (`230 s`) | `10/10` / `10/10` (`hi`) | `hi`: `2/6` (`72.9K`t)<br>**`xhigh`: `3/6`** (`1,905 s`, **`100.3K`t**) | `4/5` fl., `0` CJK, `4` hyb. | Best on `Dirty SQL` (`7/7`); `xhigh` burns `3.5×` tokens, repeats `16K` SQLite fail, still `<` Stock in Harbor |
| **[CreeJee Swift MFix](https://huggingface.co/CreeJee/Swift-Qwen4-35B-A3B-UD-Multilingual-Fix-GGUF)** (`UD-Q4_K_M`, v2.0) | **`Splash 1.9.0`:** `123–128 tok/s`, `24–25 GiB` fp<br>`llama.cpp`: `67 / 64 tok/s` | `hi`: `0/10`<br>`lo`: `6/10` | `3/3` (`79.7 s`) | `5/7` (`328 s`) | `10/10` / `10/10` (`hi`) | **`4/6`**\* (`1,330 s`) | **`0/5` (`0` CJK, `0` hyb.)** | **Cleanest Russian prose tested** (`0` CJK across 10 answers / 2 engines); proofread anyway, weaker on SQL/1-shot |
| **[AtomicChat v6 + Repair LoRA](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF)** (`AD-IQ4_XS`) | `llama.cpp`: `48 / 48 tok/s` (`61` no LoRA)<br>`Splash`: *not verified* | `0/10` / `0/10` | `3/3` (`141.3 s`) | `6/7` (`400 s`) | `hi`: `10/10` (`lo`: `0/10`) / `lo`: `10/10` | `3/6` (`1,830 s`) | `2/5` fl., `0` CJK, `2` hyb. | Uncensored branch; Repair LoRA cuts speed ~21% and does not fix 1-shot or Harbor |
| **[`oQ3h` Trellis v2](https://huggingface.co/Jundot/Qwen4-35B-A3B-oQ3h-mtp)** (3-bit) | **`Splash 1.9.0`:** **`118–134 tok/s`**, **`20.0 GiB` fp** (`18G` cap: `102–107 tok/s`)<br>`oMLX`: `56–85 tok/s` | — *(agent & plan suite)* | **`3/3` (`47.9 s` Splash** / `86.2 s` oMLX) | `5/7` (`Splash`)<br>`6/7` (`oMLX`) | **`10/10` / `10/10`** (`lo`, both) | **`4/6`** (`oMLX`, `1,509 s`) | `3/5` fl., `3` CJK, `1` hyb. | **Balanced 3-bit for `24–32 GiB` Macs** (`20 GiB` @ `120K`, `20/20` `PLAN.md`); recheck RU & finance SQL |
| **[`ISTA GSQ-RCO-IQ3_XXS`](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF)** (`3.25 bpw`, **NEW `12-22`**)\*\* | **`Splash 1.9.0` (+DFlash2):** **`173.5 / 150.5 tok/s`**, **`18.0 GiB` fp @ `160K`**<br>`llama.cpp`: `70 / 71 tok/s`, `17–18 GiB` RSS | **`0/10`** (`hi` / `lo` / `xhigh`) | **`3/3`** (`107.9 s`) | **`7/7`** (`340 s`) | `9/10` (race `Test10`) / **`10/10`** (`lo`) | **`4/6`** (`1,539 s`, `90.4K` tok) | **`5/5` fl., `6` CJK**, `0` hyb. | **Fastest & lightest (`18 GiB`) for `24 GiB` Mac coding agents + plans**; avoid for Russian prose & raw 1-shot |

*\*\* `ISTA GSQ-RCO-IQ3_XXS` (`14.47 GiB` shard 1) was paired with cached Unsloth `IQ4_NL PLE` (`10.73 GiB` shard 2, `sha256 419b9385...`) for apples-to-apples local memory parity with all other builds (ISTA's card used the `41 GB` `BF16` n-gram table). In `Splash 1.9.0`, `PLE` streams from SSD (`199 MiB` row cache) with `DFlash2` active (`3.8–4.0 tok/cycle`).*

> **Want to add or update measurements?** Tested another quant/build (e.g., `Unbound`, `Ora`, `oQ2.5h`), another effort/sampling config, or your own Mac/GPU? **Feel free to open a PR or Issue** with your exact launch command, hardware/RAM, context length, and raw outputs — verified runs will be added straight into these tables (see [`benchmarks/community/Qwen4-M6-32GB/`](benchmarks/community/Qwen4-M6-32GB/README.md) for an example submission).

---

## Benchmark Summary (6 Engines, Without Mixing Series or RAM Scales)

> **Important note on memory scales:** `phys_footprint` (`top MEM`), `RSS`, `ollama ps` (`size_vram`, excluding `ollama runner` overhead), and engine-internal counters (`Splash engine_peak`) measure different quantities; binary `GiB` and decimal `GB` are kept separate as well. Full tables are in [`benchmarks/summary_tables.md`](benchmarks/summary_tables.md) ([Русский](benchmarks/summary_tables.ru.md)).

### 1. Paired Long-Generation Series (`2,048` output tokens, `thinking=off`, `N=5`, `2026-12-08`)

| Runtime Stack | `2K` Cold TTFT / Decode | `32K` Cold TTFT / Decode | `64K` Cold TTFT / Decode | `120K` Cold TTFT / Decode | Memory (exact metric) |
|---|---|---|---|---|---|
| **`Ollama 0.40.21`** (`qwen4:latest`, `nvfp4`) | `2.15 s` / **`57.2 tok/s`** (`ctx=40K`) | `23.61 s` / **`57.3 tok/s`** (`ctx=40K`) | `50.22 s` / **`50.6 tok/s`** *(1 run → stopped `30.0 GiB > 28`)* | Skipped (`>28 GiB` at `64K`) | `phys_footprint`: `26.0 → 28.0 → 30.0 GiB` |
| **`Splash 1.7.6`** (`UD-Q4_K_M` + DFlash2, `int8`, `all`) | `0.75 s` / **`108.5 tok/s`** | `17.64 s` / **`110.5 tok/s`** | `36.22 s` / **`112.1 tok/s`** | `71.30 s` / **`109.4 tok/s`** | `phys_footprint`: **`25.0 GiB`** (`2K–120K`) |
| **`trymirai/uzu 0.7.11`** (`Mirai-M` 4-bit, `Apache-2.0`) | `0.60 s` / **`130.8 tok/s`** | `10.14 s` / **`129.8 tok/s`** | `20.94 s` / **`137.5 tok/s`** | `39.61 s` / **`133.7 tok/s`** | `phys_footprint`: **`22.0–23.0 GiB`** (`RSS 5.3 GiB`) |

*Separating `uzu` peak speeds by workload type (why 300+ tok/s screenshots are misleading):*
- **Sustained long generation of fresh text (`2,048` tok, `thinking=off`, `N=5`):** medians **`130–138 tok/s`**, peak **`148.96 tok/s`** (`120K_r4`).
- **Short JSON (`197` tok, `Exp 05`):** `212.2 tok/s`.
- **Copy-heavy text editing (`1,207` tok, `text_edit_strict`):** `312.72 tok/s` (`7.49 tok/spec_pass`) — **not** fresh code generation speed.
- **Short tool call (`16` tok):** client-side burst `480.84 tok/s` — short-buffer measurement artifact.

### 2. All 6 Engines (`Exp 02 / Exp 05`: short JSON `150–256` tok + `3` Go+Laravel coding tasks)

| Engine | `2K` Decode (short) | `64K` TTFT / Decode | `120K` inside `28 GiB` budget | 3 Go+Laravel tasks (`3/3 PASS`) |
|---|---:|---|---|---:|
| 1. `Ollama 0.40.21` (`qwen4:latest`) | `60.2 tok/s` (`26 GiB` `phys_footprint`) | `44.4 s` / `62.5 tok/s` (`29.0 GiB` fp > 28; `ollama ps` `24.92 GiB`) | Exceeded `28 GiB` already at `64K` | **`152.9 s`** |
| 2. `llama.cpp b13056` (`UD-Q4_K_M`, `f16` KV) | `50.0–52.3 tok/s` | `72.5–95.4 s` / `36.8–45.3` *(in `N=5`: `none 40.1 / d2 59.8 / d4 47.3`)* | `158.2 s` (KV+compute buffers: `11.0 GiB` `f16` → `7.2 GiB` `q8_0`) | `101.0 s` |
| 3. `oMLX 0.8.5` (`oQ4e-mtp`, `bf16 → affine4`) | `85.3 tok/s` | `28.5 → 27.4 s` / `66.0 → 71.1 tok/s` (`26 GiB` fp) | **ABORT** across all 4 KV modes (internal memory guard `27.2 GB` ≈ `25.3 GiB`) | `102.0 s` |
| 4. `Strata Metal` (`Balanced 22.64 GB` + MTP `--spec 2`) | `87.7–92.8 tok/s` | `52.5 s` / `74.8 tok/s` | **PASS:** `97.5–111.0 s` · `76.9–81.3 tok/s` (`~23 GiB` total / `13 GiB` priv) | `112.7 s` |
| 5. `Splash 1.7.6` (`UD-Q4_K_M` + DFlash2, `int8`) | `149.0 tok/s` | `30.08 s` / `164.8 tok/s` (`24.93 GiB` `engine_peak`) | **PASS:** `60.0–68.9 s` · `124.9–148.7 tok/s` (`24.71–26.52 GiB` `engine_peak`) | **`77.8 s`** (`1.97×` vs Ollama) |
| 6. `trymirai/uzu 0.7.11` (`Mirai-M` 4-bit) | `212.2 tok/s` (`197` tok, `21 GiB` fp) | `17.23 s` / `188.8 tok/s` (`22 GiB` fp) | **PASS:** `33.14 s` · `175.1 tok/s` (`23.0 GiB` fp) | **`63.0 s`** (`2.43×` vs Ollama, **#1**) |

*Single-task breakdown on `go/research-fix` (13-file Go service with 3 bugs verified by `go test -race`, all `PASS`):* `Ollama` **`83.8 s`** → `Splash` **`41.4 s`** (`2.02×`) → `uzu` **`30.2 s`** (`2.77×`).

### 3. Engine Updates Re-benchmark (`2026-12-10`, `N=3` + Harbor `core_6` `single_run (N=1)`)

> Separate dated re-benchmark after engine updates (`Splash 1.8.0`, `uzu 0.7.13`, `oMLX 0.8.6rc1`), keeping the `2026-12-08 (N=5)` baseline untouched. Client `TTFT` and `TTFA` (`first_visible_s`) are tracked separately; `HTTP 200` empty replies and aborts stay in the denominator (`ok/attempts`).

| Runtime Stack (`2026-12-10`, `N=3`) | `2K` Cold TTFT / Decode | `32K` Cold TTFT / Decode | `64K` Cold TTFT / Decode | `120K` Cold TTFT / Decode | Memory (exact metric) |
|---|---|---|---|---|---|
| **`Splash 1.8.0`** (`UD-Q4_K_M` + Inco DFlash2, `int8`) | `0.76 s` / **`113.8 tok/s`** | `16.14 s` / **`120.2 tok/s`** | `29.89 s` / **`122.1 tok/s`** | `58.55 s` / **`116.4 tok/s`** | `24.0–25.0 GiB` fp (`engine_peak` `24.73 GiB`) |
| **`Splash 1.8.0`** (`UD-Q4_K_M` + Inco DFlash2, `nvfp4`) | — | — | `36.12 s` / **`109.7 tok/s`** | `69.25 s` / **`113.4 tok/s`** | `25.0 GiB` fp (`engine_peak` **`24.18 GiB`**) |
| **`trymirai/uzu 0.7.13`** (`Mirai-M` 4-bit, `0.21.0`) | `1.06 s` / **`112.9 tok/s`** | `10.26 s` / **`120.6 tok/s`** | `21.04 s` / **`127.9 tok/s`** | `40.91 s` / **`126.9 tok/s`** | `21.0–22.0 GiB` fp (`RSS 4.64–4.71 GiB`) |
| **`oMLX 0.8.6rc1`** (`oQ4e-mtp` + DFlash2, `bf16`) | `1.22 s` / **`80.8 tok/s`** | `14.73 s` / **`74.5 tok/s`** | `31.03 s` / **`72.6 tok/s`** | **PASS:** `91.07 s` / **`68.4 tok/s`** | `23.0 → 27.0 GiB` fp (`RSS 2.55–3.82 GiB`) |
| **`oMLX 0.8.6rc1`** (`oQ4e-mtp` + DFlash2, `affine4`) | — | — | `32.21 s` / **`70.7 tok/s`** | **PASS:** `85.39 s` / **`67.5 tok/s`** | `26.0 → 27.0 GiB` fp (`RSS 2.50–2.59 GiB`) |

- **3 Go+Laravel tasks (`pi --thinking high`) & Terminal-Bench 2.1 (`Harbor`, `core_6`, `pi --effort high`, `single_run (N=1)`):**
  - **`Splash 1.8.0` (`int8`):** `3/3` Go+Laravel (`82.3 s`, `25.0 GiB`); Harbor `core_6` **`4/6`** (median `agent_exec 88.7 s`; `1` timeout on `cobol-modernization`, `1` fail on `cancel-async-tasks`).
  - **`trymirai/uzu 0.7.13` (`0.21.0`):** `3/3` Go+Laravel (`65.8 s`, `21.0 GiB`); Harbor `core_6` **`5/6`** (median `agent_exec 174.6 s`; `1` timeout on `cobol-modernization`; `0` `Reprefill` events in Harbor).
  - **`oMLX 0.8.6rc1` (`DFlash2`):** `3/3` Go+Laravel (`101.5 s`, `24.0 GiB`); Harbor `core_6` **`4/6`** (median `agent_exec 183.1 s`; `2` timeouts on `cobol-modernization` & `cancel-async-tasks`).
- **Key audit findings (`2026-12-10`):**
  - **`oMLX 0.8.6rc1` fixed `120K` ABORT:** `DFlash2` batched drafter verified active (`3/3` logs), and `adaptive_prefill_throttle` dynamically reduced chunk sizes (`1827 → 928/1088` under the `28.00 GB` dynamic ceiling) so both `bf16` and `affine4` passed `3/3` at `120K`.
  - **`uzu 0.7.13` (`backend 0.21.0`) breaking weight change & Issue `#1411`:** Layer 1 `ngram_embedding` changed from `IntSpec` (`scales/weights/zero_points`) to `records` (old Dec 8 weights fail to start); on length-truncated `2048`-tok replies, `cached_tokens == 0` still reproduced in **`3/12`** warm turns (`64K_r3`, `120K_r1`, `120K_r3` `[e3f1b92e]` `"R"+"Lock"` → `"RL"+"ock"` dropping `126,732` tok), while normal Harbor turns had **`0`** `Reprefill` resets.

### 4. `2026-12-14` (`Exp 07` / `Exp 08`) & `2026-12-20` (`Exp 09`) Updates: `Splash 1.9.0`, 3-bit `oQ3h`, Distills & `CreeJee Multilingual-Fix`

> Separate dated runs on the same `M5 Pro 48 GiB` (`28 GiB` budget, strictly 1 engine in RAM). The `2026-12-08 (N=5)` and `2026-12-10 (N=3)` baselines remain untouched. `2K–120K` throughput is `repeated (N=3)` on matched inputs (`2,048` tok, `thinking=off`); agent tasks and `Harbor core6` are `single_run (N=1)`. Full tables are in [`benchmarks/summary_tables.md`](benchmarks/summary_tables.md).

#### 4.1. Apple Silicon Runtimes (`Splash 1.8.1 → 1.9.0` & 3-bit `oQ3h` Trellis v2)

| Runtime Stack (Series) | `2K` TTFT / Decode | `32K` TTFT / Decode | `64K` TTFT / Decode | `120K` TTFT / Decode | Memory (`phys_footprint`) | Agents / `PLAN.md` (`low`) |
|---|---|---|---|---|---|---|
| **`Splash 1.8.1`** Stock `UD-Q4_K_M` (`12-14`, `N=3`) | `0.84 s` / `96.5 tok/s` | `17.48 s` / `120.1 tok/s` | `35.30 s` / `123.3 tok/s` | `71.63 s` / **`126.0 tok/s`** | `25.0 GiB` (`24.75` eng) | `pi` `3/3` (`67.5 s`), `PLAN` **`20/20`** (`220.1 s`) |
| **`Splash 1.9.0`** Stock `UD-Q4_K_M` (`12-20`, `fp32`, `N=3`) | **`0.65 s`** / `112.3 tok/s` | **`15.16 s`** / `113.5 tok/s` | **`30.46 s`** / `115.9 tok/s` | **`59.57 s`** (`-16.8%`) / `118.6 tok/s` | `25.0 GiB` (`bf16`: `24.0 GiB`) | `pi` `3/3` (`63.8 s`), `PLAN` **`20/20`** (**`184.7 s`**) |
| **`oMLX 0.8.6rc2`** + **`oQ3h`** Trellis v2 (`12-14`, `N=3`) | `1.23 s` / `84.5 tok/s` | `17.01 s` / `80.4 tok/s` | `34.98 s` / `75.8 tok/s` | `71.95 s` / `55.5 tok/s` | `20.0 → 25.0 GiB` (`RSS 3.2–4.2`) | `pi-hi` `3/3` (`86.2 s`), SQL `6/7`, `PLAN` **`20/20`**, Harbor **`4/6`** |
| **`Splash 1.9.0`** + **`oQ3h`** (`28G`, `12-20`, `N=3`) | `0.74 s` / **`117.8 tok/s`** | `16.17 s` / **`133.8 tok/s`** | `34.82 s` / `118.6 tok/s` | `66.99 s` / **`121.2 tok/s`** (`2.18×` vs oMLX) | **`20.0 GiB`** (`2K–120K`) | `pi-hi` `3/3` (**`47.9 s`**), SQL `5/7`, `PLAN` **`20/20`**, RU `3` CJK |
| **`Splash 1.9.0`** + **`oQ3h`** (`18G / 70K` cap probe on 48 GiB Mac for 24 GB target, `N=2`) | `0.95 s` / **`106.7 tok/s`** | — | `29.85 s` / **`101.5 tok/s`** | — | **`17.0–18.0 GiB`** (`81%` experts resident) | Streams `19%` of experts from SSD; not a physical `24 GiB` Mac run |

- **Separate Go coding spot-check on `Splash 1.9.0` (`--state-format bf16`, `N=3`, `1,024` tok):** median **`156.2 tok/s`** (max `157.9` client / `159.9` Splash). Distinct high-speculation coding workload — do not mix with the `112–119 tok/s` prose series.
- **`Splash 1.8.1` Energy Mode (`--gpu-share 100 / 75 / 50`, `N=2`, `1,024` tok):** `2K` `91.1 / 78.8 / 52.6 tok/s`, `32K` `92.8 / 78.7 / 51.9 tok/s` (thermal `fair`).
- **`Splash` Runtime PEFT `--lora` limit:** adapters targeting routed experts (tested with `OpenUncensored/Qwen4-35B-A3B-Uncensored-LoRA`) exit `rc=1`; Splash applies LoRA only to `lm_head`, attention layers, dense MLP, and `shared_expert`.

#### 4.2. Community Distills, `AtomicChat v6` & `CreeJee Multilingual-Fix` (`llama.cpp b13171`, `single_run N=1`)

| Model (`llama.cpp b13171`) | `Go Proxy` 1-shot (`hi` / `lo`) | `pi` 3 tasks (`hi`) | `Dirty SQL` (7Q) | `PLAN.md` (`Go Proxy` / `Cancel`) | `Harbor core6` | RU (5 cases, `seed=42`) | `Splash` |
|---|---|---|---|---|---|---|---|
| **Stock `UD-Q4_K_M`** (`high` / `low`) | `0/10` / **`10/10`** (`88.1 s`) | `3/3` (`141.3 s`) | `5/7` | `hi`: `9/10` / `10/10`; **`lo`: `10/10` / `10/10`** | **`4/6`** (`hi` & `lo`) | `0` CJK, `1` hybrid | **YES** (`1.9.0`) |
| **Fable-5 Distill** (`Q4_K_M`) | `0/10` / `0/10` (`0%` think) | `3/3` (**`67.1 s`**) | `5/7` | `9/10` (RACE) / `10/10` | `2/6` | **`5` CJK**, `1` hybrid | **NO** |
| **ukisai/Swift-Qwen4** (`Q4_K_M`, `high`) | `1/10` / `0/10` | `3/3` (`114.2 s`) | **`7/7`** | `10/10` / `10/10` | `2/6` (`16K` loops) | `0` CJK, `4` hybrids | **YES** (`1.8.0`) |
| **ukisai/Swift-Qwen4** (`Q4_K_M`, **`xhigh`**, `Exp 11` `12-22`) | **`10/10`** (`340.7 s`, `21.8K`t) / **`0/10`** (UkisAI `t=1.0`) | — | — | — | **`3/6`**\* (`1,904.8 s`, `100.3K`t) | — | **YES** (`1.8.0`) |
| **TableFree** (`Q4_K_XL`, no PLE) | `0/10` / `0/10` | `3/3` (`266.0 s`) | `5/7` | — | — | `2` CJK, `1` hybrid | **NO** |
| **AtomicChat v6 + Repair LoRA** (`AD-IQ4_XS`) | `0/10` / `0/10` | `3/3` (`141.3 s`) | `6/7` | `hi`: `10/10` (`lo`: `0/10`) / `lo`: `10/10` | `3/6` | `0` CJK, `2` hybrids | *not verified* |
| **CreeJee Swift MFix** (`UD-Q4_K_M`, `2026-12-20` v2.0) | `0/10` / `6/10` | `3/3` (`79.7 s`) | `5/7` | `10/10` / `10/10` | **`4/6`**\* | **`0/5` (`0` CJK, `0` hybrids)** | **YES (`1.9.0`: `123–128 tok/s`)** |
| **ISTA GSQ-RCO-IQ3_XXS** (`3.25 bpw`, `Exp 11` `12-22`) | `0/10` / `0/10` (`xhigh`: `0/10`) | **`3/3`** (`107.9 s`) | **`7/7`** | `lo`: `9/10` (RACE) / `10/10` | **`4/6`**\* (`1,538.7 s`, `90.4K`t) | **`5/5` (`6` CJK, `0` hybrids)** | **YES (`1.9.0`: `173.5`/`150.5 tok/s`, `18.0 GiB`)** |

*\* Scope notes for `Swift xhigh`, `ISTA`, `CreeJee`, & `oQ3h`: on `Harbor core6`, `Swift xhigh` passed `polyglot-c-py` on container state at the `450 s` timeout (`23,433` tok), regressed to `0/6` tests on `cancel-async-tasks` (timeout), and hit the exact same step-4 `16K` `<think>` cap failure on `sqlite-db-truncate` (`35,176`-char `<think>`, `/app/recover.json` missing). `ISTA GSQ-RCO-IQ3_XXS` cleanly passed `cancel-async-tasks` (`206.2 s`) and passed `polyglot-c-py` at the `450 s` timeout, while failing `sqlite-db-truncate` (step 7, `40,982`-char `<think>`) and `cobol-modernization` (timeout). `CreeJee` cleanly passed `cancel-async-tasks` (`6/6`, `142.4 s`) and `polyglot-c-py` on timeout, retaining Swift's `16K` `<think>` failure on `sqlite-db-truncate`. For `oQ3h`, `4/6` Harbor was measured on `oMLX 0.8.6rc2` (timeout-pass on `cancel-async-tasks`), whereas `121.2 tok/s @ 120K` in `20 GiB` was measured on `Splash 1.9.0`.*

### 5. Errata / Updates & Scope Limits

- **`Splash 1.8.0` update composition (`2026-12-10`):** includes both the upgraded `Splash 1.8.0` binary, an updated `unsloth/Qwen4-35B-A3B-GGUF` revision (`3260a77d6f04` vs prior `85a51187d937`), and `incoai/Qwen4-35B-A3B-DFlash2` (`c5a9152602aa`).
- **Boundary Tests (`2026-12-11`, `M5 Pro 48 GiB`):**
  - **`llama.cpp b13171` (Metal, `N=3`):** `2K` `2.85 s` / `59.3 tok/s`, `64K` `88.4 s` / `57.6 tok/s`, `120K` `182.4 s` / `51.3 tok/s` (`0.25–0.33 s` warm) — upstream `#34164` / `#33007` did not meaningfully accelerate Apple Metal over `b13056`.
  - **`Splash 1.8.0` context retention (`32K–64K`, `int8` vs `bf16`, `none` vs `high`):** **`12/12` (`156/156` checks PASS)**, early-context forgetting complaint did not reproduce.
  - **`24 GB Mac` (`LookAtMyQuant-14.7GB` vs `Splash 1.8.0` low-bit):** `lamq 0.7.0` passed `3/3` Go+Laravel (`246.9 s`) and `7/7` Dirty SQL (`611.4 s`), but hit `19–25 GiB` fp (`242.9–519.4 s` cold prefill); `Splash 1.8.0` on `UD-Q2_K_XL / UD-IQ3_XXS` held **`16–17 GiB` fp**, `119.5–130.0 tok/s`, `3/3` Go+Laravel (`70.2–78.3 s`), and `6/7` Dirty SQL.
  - **2-click GUI cost (`LM Studio` `llama.cpp@2.86.1`, `N=3`):** `51.2–52.2 tok/s`, `3/3` Go+Laravel in **`151.5 s`** (`1.84×` slower than `Splash 1.8.0`, `2.30×` slower than `uzu 0.7.13`), holding `24.3–25.1 GiB RSS` + `5.6–11.0 GiB` fp; MLX refused `oQ4e-mtp` under default guardrails.
  - **`48 GB Mac` upper bound (`kapitsa 0.2.45` + `Qwen3.8-Flash-Next 180B Q2_0`, `NI_EXPERT_CAP=0.75`, `--mem-budget 41.5`, `N=1`):** under `16.8 GB` live free RAM, auto-capped `expert store` to `10.94 GB` (`32%`), passed `3/3` Go+Laravel (`750.0 s`) and `6/7` Dirty SQL (`1,286.9 s`) at `28.6–30.2 tok/s` (`15.97 TB` SSD expert reads, `20 GiB` fp / `11–12 GiB` RSS).
  - **Unverified ecosystem release:** `Basalt 0.7.2` added `Qwen4-35B-A3B-MXFP8.basalt` alongside `NVFP4` plus faster RAM-offloaded decode for `RTX 50` (not benchmarked on our M5 Pro).
  - **Native context of `Qwen4-35B-A3B`:** **`1M` (`1,048,576` tokens)**.

---

## Prefix Cache in `uzu`, PR `#1398` / Issue `#1411` & Client-Side Bug

1. **Normal completed agent turns in `uzu 0.7.11`:** across **`21`** audited completed continuations from real coding-agent sessions, full cache resets happened **`0/21`** times, with warm TTFT **`0.139–1.074 s`** (a closed `<|im_end|>` lets the fast `try_append` path preserve exact cached token IDs).
2. **Replies truncated at `max_tokens=2048` (`finish_reason=length`):** `uzu`'s guard falls back to re-rendering and re-tokenizing the full history. In **`7/20`** continuations, the prefix cache reset to zero (`120K`: full re-prefill `39.8–40.2 s` vs `0.30–0.51 s` on a cache hit):
   - **`5/7`** — the chat template trimmed trailing whitespace/newlines (`OK\n\n` → `OK`);
   - **`2/7`** — even with byte-identical text, BPE shifted token boundaries (`"R"+"Lock"` → `"RL"+"ock"`, dropping `126,717` cached tokens; and `VIP` `[53, 3191]` → `[95389]`).
3. **Upstream status:**
   - **PR [`trymirai/uzu#1398`](https://github.com/trymirai/uzu/pull/1398)** (*Preserve cached token prefixes after truncated text replies*) — **closed without merging** by maintainer `uuuvn` ahead of a full module rewrite (*"this entire code will be rewritten"*). On the controlled long dialog (~`125K`, truncated `text-only` reply), the patch reduced continuation TTFT from **`35.14 s` to `0.37 s`** (`0 → 124,779` cached tokens) and cut the full 3-turn dialog from **`70.08 s` to `42.15 s`** (`-39.9%`, identical replies). Scope limit: applies only to unmodified truncated `text-only` replies; did not produce an overall speedup on reasoning-heavy Go-proxy agent runs where reasoning length and retries dominated wall time.
   - **Issue [`trymirai/uzu#1411`](https://github.com/trymirai/uzu/issues/1411)** — **open**, with a minimal reproduction for the rewritten architecture.
   - **Practical workaround today:** keep generous `max_tokens` headroom in `uzu` so replies finish cleanly instead of hitting the length cap mid-sentence.
4. **Client anti-pattern (`Splash`, `oMLX`, `llama.cpp`):** dynamically adding a `tools` array only starting on turn 2 wiped **`99.5–100%`** of the prefix cache across all three engines (`+60–160 s` re-prefill at `120K`). Always send a stable `tools` list from turn 1.
5. **Independent community confirmation ([Issue `#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1), `@ovudod74`, `Mac mini M6 32 GiB`):** in the short `cut64` case (64 output tokens), both `Mirai 0.7.14` modes dropped to **`0`** cached tokens after `finish_reason=length` (vs **`7,548`** after `stop`), while both `Splash 1.8.1` modes retained **`7,520`** after either (not universal across larger prompts); changing the `tools` description dropped cache reuse to **`0`** across all four stacks.

---

## Three Verified Tuning Findings (and Tips That Failed `N=5` Repeats)

1. **`Splash --verify-rows all` vs `auto` (`N=5`, `2,048` tok):** median decode gain was **`+2.8%`** (`2K`), **`+3.5%`** (`32K`), **`+3.0%`** (`64K`), **`+10.2%`** (`120K`), while total request wall time at `120K` was actually `~2%` slower in median (`wall_ratio=1.019`). Fine to leave on, but the `+17–43%` claims from single short runs did not hold up in repeats.
2. **`llama.cpp` (`b13056`):**
   - `-lzm auto` is already enabled **by default** (loads needed rows of eligible `PLE` tensors on demand from disk via `mmap`).
   - At `64K` (`N=5`), median decode speeds were: `none` **`40.10`** / `draft=2` **`59.81`** / `draft=4` **`47.32 tok/s`**. Start with **`--spec-draft-n-max 2`** (a blanket "never use `draft=4`" rule from a single run was overturned).
   - At `120K`, add **`-ctk q8_0 -ctv q8_0`**: KV+compute buffers drop from **`11.00 GiB`** (`f16`, `53.07 tok/s`) to **`7.20 GiB`** (`-34.5%`, `53.63 tok/s`). In `Splash`, `int8` KV is already the default.
3. **December 7 `MTP` patch (`rev 252c8a4e`, `N=3`, `SHA256`-verified copy of `UD-Q4_K_M`):** at `2K` (`draft=2`), median paired speedup was around **`+6%`** (`55.39 → 59.44 tok/s`, spread `-2%..+11%`); at `64K`, speed stayed flat (`63.45` vs `63.22 tok/s`) even though acceptance rose from `69.3%` to `78.2%`; all `6/6` `draft=2` pairs and `3/3` Russian outputs matched **byte-for-byte** (including stray foreign-language tokens).

---

## Launch Commands & Non-English (Russian) Text Repair

- **Launch commands (`run_recipes.sh`, `v1.14`):** [`run_recipes.sh`](run_recipes.sh) and [`run_recipes.txt`](run_recipes.txt) ([Русский](run_recipes.ru.txt)) — includes **`Splash 1.9.0`** (Stock `UD-Q4_K_M`, native 3-bit `oQ3h` in `28G` & `18G` modes, **`ISTA GSQ-RCO-IQ3_XXS`** at `18.0 GiB` fp / `150–173 tok/s`, and `CreeJee Multilingual-Fix`) and **`oMLX 0.8.6rc2 / 0.8.7+`** (`oQ3h` / `oQ4e`).
- **Merged weights `CreeJee/Swift-Qwen4-35B-A3B-UD-Multilingual-Fix-GGUF` (`UD-Q4_K_M`, `2026-12-20` v2.0, `Exp 09`):** first tested build that eliminated CJK bleed and Cyrillic-Latin hybrids in Russian prose: **`0/5`** flagged (`0` CJK, `0` hybrids) on `llama.cpp b13171` and **`0` CJK / `0` hybrids** (`1/5` from 3 plain English words `problem/state/store`) on `Splash 1.9.0` at **`123.4–128.0 tok/s`**. Scored **`4/6`** on `Harbor core6` (caveats: retains Swift's `16K` `<think>` failure on `sqlite-db-truncate`, drops Dirty SQL from `7/7` to `5/7`, and scores `0/10` high / `6/10` low on 1-shot `Go Proxy`).
- **Standalone language LoRA `LPFchan v3.2` (`17.67 MiB`, `llama.cpp`, `MTP off`, `scale=1.0`):** on its own across `5` Russian technical explanations/docs, language mixing remained (`3/5` without adapter, `4/5` with adapter). The official `Qwen 4` model card also warns that a high `presence_penalty` can worsen language mixing.
- **Working workaround on Stock weights:** a second pass with a strict system prompt and manual `diff` review — [`text_repair_recipe.txt`](text_repair_recipe.txt) ([Русский](text_repair_recipe.ru.txt)). Across `6` explanations, a naive "fix the language" prompt silently localized `10,000 cents` into `kopecks` and translated `event_id` / `account_id` / `amount_cents`; the strict v2 prompt preserved all checked numbers, currencies, and field identifiers in `6/6` runs (note: it does not fix factual errors in the original text).

---

## 2-Request Smoke-Test Checklist After Launch

After starting any engine from [`run_recipes.sh`](run_recipes.sh), send **two consecutive requests** against the same project (same system prompt and identical `tools` list):

- [ ] **Memory stays in budget:** check process `phys_footprint` (`top -pid <PID> -stats pid,command,mem,rsize` or Activity Monitor → Memory), not just `ollama ps`. On a `48 GiB` Mac, target `<= 28 GiB` for inference.
- [ ] **Prefix cache actually hits:** turn 2 on the same history starts in **`~0.2–1.0 s`** instead of re-prefilling for tens of seconds. In `uzu`, verify turn 1 finished cleanly (`finish_reason=stop`, not `length`).
- [ ] **Safe prose editing without silent substitutions (if using a 2nd pass):** run your explanation through [`text_repair_recipe.txt`](text_repair_recipe.txt) and inspect the `diff` — every number, unit (`cents`/`kopecks`), API identifier, and negation must remain untouched.

---

## Community Configs (Updated from Reader Benchmarks)

Drop your Mac or GPU, RAM/VRAM, engine, quant/format, and measured `tok/s` (ideally with context length, output length, and a quality check) in the YouTube comments or **open a PR / Issue directly in this repo** — verified setups will be added here.

| Hardware / Chip | RAM / VRAM | Engine & Version | Model / Quant | Context | Speed (TTFT / Decode) | Memory | Source & Caveats |
|---|---:|---|---|---|---|---|---|
| MacBook Pro M5 Pro | `48 GiB` | `trymirai/uzu 0.7.11` | `Mirai-M` 4-bit (`Apache-2.0`) | `2K–120K` (`2,048` tok) | `0.6–39.6 s` / `130–138 tok/s` | `22.0–23.0 GiB` `phys_footprint` | Author bench (`2026-12-08`, `N=5`) |
| MacBook Pro M5 Pro | `48 GiB` | `Splash 1.7.6` | `UD-Q4_K_M` + DFlash2 (`int8`) | `2K–120K` (`2,048` tok) | `0.75–71.3 s` / `108–112 tok/s` | `25.0 GiB` `phys_footprint` | Author bench (`2026-12-08`, `N=5`) |
| MacBook Pro M5 Pro | `48 GiB` | `Ollama 0.40.21` | `qwen4:latest` (`nvfp4`) | `2K–32K` (`ctx=40K`) | `2.15–23.6 s` / `57 tok/s` | `26.0–28.0 GiB` `phys_footprint` | Author bench (`2026-12-08`, `N=5`) |
| NVIDIA RTX 4070 Ti (headless) | `12 GiB` VRAM | `llama.cpp` (`q8_0` KV, FA, `draft-mtp` `d=2`) | `Q5_K_M` | `49K` / `262K` | `10.8K` prefill `26.2→29.4 s` / `35.5→41.3` (`49K`), `31.7→36.5 tok/s` (`262K`, `+15–16%`) | `11.0–11.2 GiB` VRAM peak | Community (`2026-12-10`, `N=5`, `100/100` code checks PASS) |
| NVIDIA RTX 4070 Ti (headless) | `12 GiB` VRAM | `Strata` CUDA vs `Ollama` (`Q4` / `Q5` / `UD-IQ4_XS`) | `UD-IQ4_XS`, `Q4`, `Q5` | Short (`N=5`), `110K` log (`N=1`), async-cache (`18` tests) | `110K` TTFT **`336.2 s → 19.4 s`** (`17.3×`); short decode **`36.8 → 166.1 tok/s`** (`4.5×`); async-cache w/ `thinking=high` (`max_tokens=8192`): `Strata` **`18/18`** (`44.6 s` `IQ4_XS`, `108.1 s` `Q4`, `130.1 s` `Q5`) vs `Ollama` `0/18 → 17/18` (`182.6–247.2 s`, timed out on 1st pass); `Q5 off`: `Strata` `18/18` (`24.3 s`) vs `Ollama` `18/18` (`43.6 s`) | `12 GiB` VRAM (+ all 8 CPU cores utilized in `Strata` vs ~1.5 in `Ollama`) | Community (`2026-12-10`); `max_tokens=4096` truncated `thinking=high` replies (`7,484` tok total), and `xhigh` (`17/18`) did not beat `high` (`18/18`) |
| NVIDIA RTX 2060 | `6 GiB` VRAM | `Strata Compact` | `Compact` | Short prompts | `~19.6 tok/s` | `6 GiB` VRAM | Community observation (`2026-12-10`): heavy compression / tight VRAM (`6–10 GiB`) at long context (`~140K`) can trigger degradation, loops, and cache resets |
| NVIDIA RTX 3070 + Ryzen 9 5950X ([`boolkin`](https://boolkin.github.io/Strata-bench-Qwen4/index.html)) | `8 GiB` VRAM + `30.3 GiB` RAM (`~24 GiB` used) | `Strata 0.2.28` (`strata-q4-lite 0.1.75.1`, `KV int8`, `MTP on`, `xhigh`) | `UD-IQ4_XS` (`native q4exp`) / `Compact` / `Balanced` | `64K` (39 runs / 6 HTML5 games) | **`102.1 tok/s`** (`UD-IQ4_XS`, prefill up to `2,669 t/s`, **`18/18` PASS**); `Compact`: `62.1 t/s` (`5/14` PASS, `363.2K` reasoning); `Balanced`: `30.2 t/s` (`6/7` PASS) | `8 GiB` VRAM + `~24 GiB` RAM | Community benchmark (`boolkin`, reproducible `Ubuntu`, CUDA `13.2` report): `UD-IQ4_XS` took `31.5 min` vs `111.7 min` on `Compact` (`4–5×` fewer wasted reasoning tokens) |
| NVIDIA RTX 3060 + `32 GiB` RAM | `12 GiB` VRAM + `32 GiB` RAM | `RustingStrata 1.7.0`, `KV Q8` | `UD-Q4_K_XL` | `240K` | `41 tok/s` (cold prefill `622 t/s`) | `12 GiB` VRAM + `32 GiB` RAM | Community report (`@pashkov.nn`, `2026-12-11`, commenter-reported numbers) |
| NVIDIA RTX 5070 Ti + `32 GiB` RAM | `16 GiB` VRAM + `32 GiB` RAM | `Strata 0.2.2.9` + `dflash 2` | `UD-Q4_XS` | `512K` | `160–180 tok/s` (dips to `130 tok/s`) | `16 GiB` VRAM + `32 GiB` RAM | Community report (`@underwood_and_glass`, `2026-12-11`, commenter-reported numbers) |
| AMD RX 7900 XTX + `32 GiB` RAM | `24 GiB` VRAM + `32 GiB` RAM | Custom engine vs `Ollama` | `Qwen 4` | — | **`107–115 tok/s`** (vs `45–60 tok/s` in `Ollama`) | `24 GiB` VRAM + `32 GiB` RAM | Community report (`@alex_shemor`, `2026-12-11`, commenter-reported numbers) |
| AMD Strix Halo (Windows) | Unified / APU | `Unsloth Studio ROCm` | `Q8` | — | `~40 tok/s` | — | Community report (`@bali.ilya`, `2026-12-11`, commenter-reported numbers) |
| NVIDIA `2× RTX 3090` | `2× 24 GiB` VRAM | `vLLM FP8 + MTP-1` (`PLE FP8` in RAM) | `Qwen 4 FP8` | — | **`160 tok/s`** / `6,000 t/s` prefill | `2× 24 GiB` VRAM + RAM | Community report (`@250.aslan`, `2026-12-11`, commenter-reported numbers) |
| Apple MacBook Pro M4 Max | — | `trymirai/uzu` | `Qwen 4` | — | `0.23 s` TTFT (`1,148.35 t/s` prefill) / **`160.56 tok/s`** | — | Community report (`@sabahzinnur`, `2026-12-11`, commenter-reported numbers) |
| Apple MacBook Pro 16" M2 Max (38 GPU) | `64 GiB` Unified | `Strata` / `llama.cpp` | `Strata Ultra 256K` / `Qwen3.8-Flash-Next IQ3_S` | — | avg **`57 tok/s`** (`40–80 tok/s`, `Strata Ultra 256K`); `44.5 tok/s` (`Qwen3.8 IQ3_S`) | `64 GiB` Unified | Community report (`@SergRefraction`, `2026-12-10`, commenter-reported numbers) |
| Apple MacBook Pro 16" M3 Max | `36 GiB` Unified | `Ollama` / `LM Studio` (`MLX`) | `qwen4-35b-a3b-nvfp4` | — | **`57 tok/s`** | `36 GiB` Unified | Community report (`@vitaly-f`, `2026-12-12`, commenter-reported numbers) |
| NVIDIA RTX 5060 + Ryzen 7 5700X | `8 GiB` VRAM + `32 GiB` DDR4 | `PolyStrata` | `Qwen 4` | — | **`60–90 tok/s`** in real coding (peak **`126 tok/s`**) | `8 GiB` VRAM + `32 GiB` DDR4 | Community report (`@yogiri_ru`, `2026-12-13`, commenter-reported numbers) |
| NVIDIA RTX 3090 + `64 GiB` DDR4 | `24 GiB` VRAM + `64 GiB` DDR4 | `Strata` | `Qwen 4` (`Q3`) | — | **`200+ tok/s`** | `24 GiB` VRAM + `64 GiB` DDR4 | Community report (`@pavelandreev_`, `2026-12-13`, commenter-reported numbers) |
| NVIDIA RTX 5080 + Ryzen 9 9950X3D | `16 GiB` VRAM + `64 GiB` DDR5 | `Basalt` (Blackwell) | `Qwen 4` | — | avg **`260–360 tok/s`** (peak up to **`560 tok/s`**) | `16 GiB` VRAM + `64 GiB` DDR5 | Community report (`@ForwardGT`, `2026-12-14`, commenter-reported numbers) |
| Apple MacBook Air M5 | `24 GiB` Unified | `Splash 1.8.0` + `Hermes 1.0.3` (default settings) | `nokeepai/Qwen4-35B-A3B-Unbound-GGUF:IQ3_XXS` | `256K` | **`45–66 tok/s`** (slows as context fills; earlier `Magnitude + zcode` at `512K`: `19 tok/s`) | `24 GiB` Unified | Community report (`@VitaliyHAN`, `2026-12-14`, commenter-reported numbers) |
| Apple MacBook Pro M3 Pro | `36 GiB` Unified | `oMLX 0.8.6rc2` (`Use external engine: Splash`) | `Qwen4-35B-A3B-oQ4e-mtp` | `64K` | `2.50 s` TTFT / avg **`50.1 tok/s`** (`2026-12-15`, `cache 87.9%` / `8,567` tok; total `12,254` tok in `51.3 s`) → avg **`64.1 tok/s`** (`2026-12-16`, same `64K` ctx after updating model & macOS `27.3`, `+28%`) | `36 GiB` Unified | Community report (`@nikaberidze6129`, `2026-12-15` / updated `2026-12-16`, commenter-reported numbers; exact new model revision not specified) |
| Apple Mac mini M6 (12 GPU) + `2 TB` ext. NVMe (`OWC Express 1M2 40G`) | `32 GiB` Unified | `Mirai 0.7.14` vs `Splash 1.8.1` (`temp=0`, `seed=8317`, `reasoning=off`, matched `128K` prompt) | `Mirai-M` (`DFlash` / `AR`) vs `UD-IQ4_XS` + `DFlash2` (`NVFP4` / `INT8` KV) | `128K` (`130,681` in / `160` out, cold) | `Mirai DFlash`: `57.36 s` TTFT (`2,289.5 t/s`) / **`64.2 tok/s`** (`AR`: `57.08 s` / **`46.2 tok/s`**); `Splash NVFP4`: `96.28 s` (`1,357.5 t/s`) / **`59.1 tok/s`** (`INT8`: `99.18 s` / **`60.8 tok/s`**) | `32 GiB` Unified | Community ([`#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1), `@ovudod74` / `@oleg7412`, `2026-12-15`, `N=1`, [report](benchmarks/community/Qwen4-M6-32GB/README.md)): stack comparison (different weight/draft/cache packages); `cut64` in `Mirai` dropped cache to `0` after `length` |
| Apple Mac mini M6 (12 GPU) + `2 TB` ext. NVMe (`OWC Express 1M2 40G`) | `32 GiB` Unified | `Splash 1.8.1` profile `SL` (`25G` mem / `12G` disk KV / `64G` write cap, `NVFP4` KV, `--language-only`, `--persistent-cache`) | `Qwen4-35B-A3B UD-IQ4_XS` + `DFlash2` | **Highest full tool task:** `512K` · **Cached max:** `1,048,150` (`1,048,127` in: `786,208` cached + `261,919` new, `23` out; **not cold**) | `512K` 7-step tool task **`7/7 PASS`** (first TTFT `459.34 s`, total `463.92 s`); `1M` extension TTFT `361.72 s` (3-code check ok; no long generation verified); disk restore `130,848` tok: `0.603 s` TTFT | `25G` engine budget + ext. NVMe (`PLE` + persistent KV on disk) | Community ([`#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1), `@ovudod74` / `@oleg7412`, `2026-12-15`, `N=1`, [report](benchmarks/community/Qwen4-M6-32GB/README.md)): separate from `SG` below; full tool task not attempted above `512K` |
| Apple Mac mini M6 (12 GPU) + `2 TB` ext. NVMe (`OWC Express 1M2 40G`) | `32 GiB` Unified | `Splash 1.8.1` profile `SG` (`26G` mem / `14G` disk KV / `96G` write cap, `NVFP4` KV, `--language-only`, `--persistent-cache`) | `Qwen4-35B-A3B UD-IQ4_XS` + `DFlash2` | **Continuous growth:** `225 → 1,037,801` tok (`28` additions, text-only) | Median decode across 3 probes (`N=1` each): **`61.8`** (`256K`), **`66.7`** (`512K`), **`62.4`** (`768K`), **`52.5 tok/s`** (`992K`); `+16K` TTFT `14.20 / 17.35 / 21.18 / 23.96 s`; prefix cache `28/28`, markers `27/28` (`12/12` probes) | `26.24 GiB` peak group fp (`Swap 0`, `Normal`); writes `21.22 MiB` int. SSD / `11.85 GiB` ext. NVMe | Community ([`#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1), `@ovudod74` / `@oleg7412`, `2026-12-15`, `N=1`, [report](benchmarks/community/Qwen4-M6-32GB/README.md)): active KV spill reads `0` (`≤512K`), `6.50 GiB` (`768K`), `14.26 GiB` (`992K` `+16K`), `4.81 GiB` for `+1K` near `1M`; author targets `256–512K` (`768K` selectively) |
| Apple M1 Max | `32 GiB` Unified | `mlx serve` (`8-bit` context / KV) | `Qwen 4` (`oQ4e`) | `128K` | **`40 tok/s`** | `32 GiB` Unified | Community report (`@SpiritGym.`, `2026-12-16`, commenter-reported numbers) |
| NVIDIA RTX 5070 Ti (desktop) / RTX 4080 (laptop) | `16 GiB` / `12 GiB` VRAM | Desktop & laptop setups (engine not specified) | `Qwen 4` (4-bit) | `256K–512K` | `5070 Ti`: **`300–370 tok/s`** long / `~280` short / `15–16K tok/s` prefill (`80–120K` warm `~5–7 s`); laptop `4080 12 GiB`: **`~200 tok/s`** long / `150` short | `16 GiB` / `12 GiB` VRAM | Community report (`@OneLessReasonToSmile`, `2026-12-17`, commenter-reported numbers) |
| Apple Mac M6 | `24 GiB` Unified | `Splash` (`--kv-format nvfp4 --weights auto --language-only --activations auto`) + raised macOS `sysctl` wired limit (`iogpu.wired_limit_mb=21504`) | `oQ3h` | `250K` capped (`356K` reported available) | — | `24 GiB` Unified (heavy apps closed) | Community config (`@Saeranya1`, `2026-12-22`, commenter-reported settings) |
| *Your setup* | *...* | *...* | *...* | *...* | *...* | *...* | *Open a PR / Issue or comment* |

---

## Repository Structure

```text
├── README.md                      # English main guide, Mac matrix, cache audit & checklist
├── README.ru.md                   # Русская шпаргалка, матрица Mac, выводы по кэшу и чек-лист
├── LOCAL_AI_QUICKSTART.md         # Evergreen 3-layer local AI guide (English)
├── LOCAL_AI_QUICKSTART.ru.md      # Вечнозелёный старт «Локальный ИИ с нуля без каши» (RU)
├── run_recipes.sh                 # Executable launcher script (uzu / splash / splash-oq3h / splash-ista / splash-creejee / omlx / llama / ollama)
├── run_recipes.txt                # Verified launch commands with path placeholders (English, v1.14)
├── run_recipes.ru.txt             # Проверенные команды запуска (Русский, v1.14)
├── text_repair_recipe.txt         # Strict v2 second-pass repair prompt + diff example (English)
├── text_repair_recipe.ru.txt      # Строгий v2-промпт 2-го прохода для русского + diff (Русский)
├── benchmarks/
│   ├── summary_tables.md          # Full tables: 6 engines, KV, Smart Zone 145.5K, N=5 (English)
│   ├── summary_tables.ru.md       # Полные таблицы замеров (Русский)
│   └── community/
│       └── Qwen4-M6-32GB/         # Verbatim Issue #1 report (@ovudod74): EN/RU, 164-call CSV, verify.py
└── LICENSE                        # MIT
```

---

## Changelog

- **`2026-12-22` — v1.14 (All-Builds Summary Table + EP08 Follow-Up Verification `Exp 11`: `Swift xhigh` & `ISTA GSQ-RCO-IQ3_XXS`):**
  - Added a top-level **All-Builds Summary Table (EP08 + Follow-Up Checks)** directly in `README.md` / `README.ru.md` combining Stock + all 6 EP08 builds + `Exp 11` follow-ups in one scannable matrix, plus an open PR/Issue invitation for community runs.
  - **Track 1 (`ukisai/Swift-Qwen4-35B-A3B-GGUF` `Q4_K_M` at `reasoning_effort=xhigh`, `llama.cpp b13171`):** verified in response to viewer feedback on the Swift README. `Go Proxy` 1-shot fixed to **`10/10`** on Exp 07 default sampling (`340.7 s` / `21,790` tok — `3.6–3.9×` slower/larger than `Stock low`), failed compilation (**`0/10`**) on UkisAI README sampling (`temp=1.0, top_p=0.95, top_k=20`), `go/intervals` PASS (`198.0 s` / `12,634` tok), and `Harbor core6` scored **`3/6`** (`1,904.8 s`, **`100,272` tok**, `+61%` vs Stock `4/6`), repeating the identical step-4 `16K` `<think>` failure on `sqlite-db-truncate`.
  - **Track 2 (`ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` `IQ3_XXS`, `3.25 bpw`, `14.47 GiB` + cached Unsloth `IQ4_NL PLE`):** loaded out of the box in **`Splash 1.9.0` + `DFlash2`** (`3.8–4.0 tok/cycle`) at **`173.5 tok/s` (`2K`) / `150.5 tok/s` (`64K`)** in **`18.0 GiB` `phys_footprint`** on `160K` context (faster and `2 GiB` lighter than `oQ3h`). In `llama.cpp b13171` (`69.9 / 70.5 tok/s`, `17.3–18.4 GiB` RSS): **`4/6` Harbor**, **`7/7` Dirty SQL**, **`3/3` `pi` (`107.9 s`)**, `PLAN.md` `9/10` (race `Test10`) / `10/10`; trade-offs: **`5/5` RU flags (`6` CJK)** and **`0/10`** raw 1-shot `Go Proxy` across all efforts.
  - Added `splash-ista` to `run_recipes.sh` / `run_recipes.txt` / `run_recipes.ru.txt`, detailed Exp 11 tables in `benchmarks/summary_tables.md` / `summary_tables.ru.md`, and `@Saeranya1`'s `Mac M6 24 GiB` `sysctl` + `Splash` `oQ3h` config.
- **`2026-12-20` — v1.13 (`Splash 1.9.0`, native 3-bit `oQ3h`, `oMLX 0.8.6rc2`, `Exp 07` distills, `AtomicChat v6` & `CreeJee Swift Multilingual-Fix` v2.0):**
  - Added dated `Exp 08` (`2026-12-14`) and `Exp 09` (`2026-12-20`) results without altering `2026-12-08` / `2026-12-10` baselines:
    - **`Splash 1.9.0` Stock (`UD-Q4_K_M`, `N=3`):** cut `120K` cold prefill `-16.8%` vs `1.8.1` (`71.63 s → 59.57 s`), prose decode `112.3–118.6 tok/s` (`25.0 GiB` fp, `bf16` `24.0 GiB`), pure Go coding **`156.2 tok/s`** (`N=3`, `bf16`), `PLAN.md` `20/20` in `184.7 s`.
    - **`Splash 1.9.0` + `Jundot/Qwen4-35B-A3B-oQ3h-mtp` (`N=3`):** **`117.8–133.8 tok/s`** (`121.2 tok/s` at `120K`, `2.18×` faster than `oMLX 0.8.6rc2`) in just **`20.0 GiB` `phys_footprint`**; `--max-memory 18G --max-context 70K` cap probe for `24 GB Macs` (measured on the `48 GiB` bench, `N=2`) holds **`101.5–106.7 tok/s`** in **`17.0–18.0 GiB`** fp by streaming `19%` of experts from SSD.
    - **`oMLX 0.8.6rc2` + `oQ3h` (`Exp 08`):** `55.5–84.5 tok/s` (`20–25 GiB` fp), `6/7` Dirty SQL, `20/20` `PLAN.md`, **`4/6` Harbor `core6`** (`single_run N=1`).
    - **Community distills (`Exp 07` + `Exp 08` + `Exp 09`, unified `llama.cpp b13171`):** added full comparison of `Stock high/low` (`4/6` Harbor, `30/30` `PLAN.md` at `low`), `Fable-5` (`2/6`), `ukisai/Swift` (`2/6`, `7/7` SQL), `TableFree`, `AtomicChat v6 ± Repair LoRA` (`3/6`), and **`CreeJee/Swift-Qwen4-35B-A3B-UD-Multilingual-Fix-GGUF` (`2026-12-20` v2.0)** (`0/5` RU flags, `0` CJK / `0` hybrids, `4/6` Harbor, `123.4–128.0 tok/s` on `Splash 1.9.0`).
  - Updated `run_recipes.sh`, `run_recipes.txt`, `run_recipes.ru.txt`, and full tables in `benchmarks/summary_tables.md` / `summary_tables.ru.md`.
  - Updated community table clarifications: `@SpiritGym.` (`128K` context for `40 tok/s` on `M1 Max 32 GiB`), `@nikaberidze6129` (confirmed `64K` for `64.1 tok/s` on `macOS 27.3`), and added `@OneLessReasonToSmile` (`RTX 5070 Ti` / laptop `RTX 4080 12 GiB`).
- **`2026-12-16` — v1.12 (Community M1 Max Report & M3 Pro `macOS 27.3` Update):**
  - Updated `@nikaberidze6129`'s `M3 Pro 36 GiB` entry: after updating the model and macOS to `27.3`, average decode rose from `50.1` to `64.1 tok/s` (`+28%`, commenter-reported).
  - Added `@SpiritGym.` community report: `Apple M1 Max 32 GiB` on `mlx serve` (`8-bit` context/KV) with `Qwen 4 (oQ4e)` at `40 tok/s`.
- **`2026-12-15` — v1.11 (Issue `#1` Verbatim Dataset & Split Mac mini M6 `32 GiB` Entries):**
  - Added `@ovudod74` / `@oleg7412`'s full supporting package verbatim under [`benchmarks/community/Qwen4-M6-32GB/`](benchmarks/community/Qwen4-M6-32GB/README.md) (EN/RU reports, 164-call CSV, telemetry, `SHA256SUMS.txt` verified via `python3 -IB scripts/verify.py`; from [Issue `#1`](https://github.com/yushkevichv/qwen4-mac-tuning/issues/1)).
  - Split the single `v1.10` M6 row into three separate `N=1` rows (`128K` matched `Mirai 0.7.14` vs `Splash 1.8.1`, `SL` `25G`, and `SG` `26G`) so `cached max`, `continuous growth`, and `highest full tool task` are clearly separated and `1M` is explicitly marked as partially cached (not cold).
  - Noted the independent prefix-cache confirmation (`Mirai 0.7.14` `cut64` drop to `0` after `length`, `tools`-change reset across all 4 stacks).
- **`2026-12-15` — v1.10 (Community Mac mini M6 32 GiB + External NVMe `1M` Context Report):**
  - Added `@oleg7412` community report: `Mac mini M6 32 GiB` + `OWC Express 1M2 40G` (`2 TB` NVMe) on `Splash 1.8.1` (`NVFP4` KV, text-only, `26 GiB` engine memory, persistent cache on external NVMe) with `Qwen4-35B-A3B UD-IQ4_XS + DFlash2` — up to `1,048,150` tok (`66.7 tok/s` at `512K`, `62.4` at `768K`, `52.5` at `992K`, `7/7 PASS` 7-step agent test at `512K`, `0.603 s` TTFT restoring `130,848` tok, `Swap 0`, `21.22 MiB` internal SSD / `11.85 GiB` external NVMe writes).
- **`2026-12-15` — v1.9 (Community M3 Pro 36 GiB `oMLX 0.8.6rc2` + `Splash` Report):**
  - Added `@nikaberidze6129` community report: `M3 Pro 36 GiB` on `oMLX 0.8.6rc2` (`Use external engine: Splash`) with `Qwen4-35B-A3B-oQ4e-mtp` at `64K` (`50.1 tok/s` avg, `2.50 s` TTFT, `87.9%` cache hit).
- **`2026-12-14` — v1.8 (Community 24 GiB MacBook Air M5 Report):**
  - Added `@VitaliyHAN` community report: `MacBook Air M5 24 GiB` on `Splash 1.8.0 + Hermes 1.0.3` with `nokeepai/Qwen4-35B-A3B-Unbound-GGUF:IQ3_XXS` (`256K` ctx, `45–66 tok/s`).
- **`2026-12-14` — v1.7 (Community RTX 5080 / Basalt Report):**
  - Added `@ForwardGT` community report: `NVIDIA RTX 5080 16 GiB + Ryzen 9 9950X3D + 64 GiB DDR5` on `Basalt` (`260–360 tok/s` average, up to `560 tok/s` peak).
- **`2026-12-13` — v1.6 (Community Mac & GPU Benchmarks Update):**
  - Added 5 community hardware reports from YouTube comments: `M4 Max` (`uzu`, `160.56 tok/s`), `M2 Max 64 GiB` (`Strata Ultra 256K`, avg `57 tok/s`), `M3 Max 36 GiB` (`qwen4-35b-a3b-nvfp4`, `57 tok/s`), `RTX 5060 8 GiB + Ryzen 7 5700X` (`PolyStrata`, `60–90 tok/s`, peak `126 tok/s`), and `RTX 3090 + 64 GiB DDR4` (`Strata Q3`, `200+ tok/s`).
- **`2026-12-11` — v1.5 (Boundary Tests A–D + Evergreen Quickstart + Community GPU Reports):**
  - Added boundary measurements on `M5 Pro 48 GiB`: `24 GB Mac` (`LookAtMyQuant-14.7GB` in `lamq 0.7.0` vs `Splash 1.8.0` `UD-Q2_K_XL / UD-IQ3_XXS`), GUI (`LM Studio` `llama.cpp@2.86.1`), `kapitsa 0.2.45` (`Qwen3.8-Flash-Next Q2_0`), fresh `llama.cpp b13171` Metal, and `Splash 1.8.0` context-retention audit (`12/12` = `156/156` checks PASS).
  - Added `boolkin` (`RTX 3070 8 GB`) + 5 community GPU reports (`RTX 3060 / 5070 Ti / 2×3090`, `RX 7900 XTX`, `AMD Strix Halo`), plus evergreen [`LOCAL_AI_QUICKSTART.md`](LOCAL_AI_QUICKSTART.md) and [`LOCAL_AI_QUICKSTART.ru.md`](LOCAL_AI_QUICKSTART.ru.md).
- **`2026-12-10` — v1.4 (`Splash 1.8.0`, `uzu 0.7.13`, `oMLX 0.8.6rc1` re-benchmark `N=3` + Harbor `core_6` `single_run (N=1)`):**
  - Added dated `2026-12-10 (N=3)` benchmark results without altering `2026-12-08 (N=5)`: `oMLX 0.8.6rc1` (`DFlash2` + `adaptive_prefill_throttle`) now passes `120K` (`3/3` in `bf16` and `affine4`), `Splash 1.8.0` (`GGUF rev 3260a77d6f04` + `Inco DFlash2`) reaches `113.8–122.1 tok/s` (`int8`) and `24.18 GiB` `engine_peak` (`nvfp4`), and `uzu 0.7.13` (`0.21.0` `records` weights) holds `112.9–127.9 tok/s` (`21–22 GiB` fp) with `3/12` `Reprefill` still reproducing on truncated speed turns (`0` in Harbor).
  - Added Harbor Terminal-Bench 2.1 `core_6` (`pi --effort high`, `single_run (N=1)`): `Splash 1.8.0` `4/6`, `uzu 0.7.13` `5/6`, `oMLX 0.8.6rc1` `4/6`.
  - Added `Errata / Updates` (`llama.cpp b13156` vs `b13056` baseline, `RTX 2060 6 GiB` `Strata Compact` community note, `Basalt 0.7.2`, `LookAtMyQuant v0.6.2 / v0.7.0`).
- **`2026-12-10` — v1.3 (RTX 4070 Ti follow-up: `thinking=high` + `max_tokens=8192` & same-quant `Q4`/`Q5` matrix):**
  - Updated the community `RTX 4070 Ti 12 GiB` `Strata` vs `Ollama` entry with follow-up controlled runs: once `thinking=high` and `max_tokens=8192` were enabled (initial `15/18` was caused by `thinking=off` / `4096`-token truncation on a `7,484`-token reply), `Strata` passed **`18/18`** on `UD-IQ4_XS` (`44.6 s`), `Q4` (`108.1 s`), and `Q5` (`130.1 s`) — roughly `~2×` faster than `Ollama` on matching quants (`182.6–247.2 s`, `0/18 → 17/18`) while utilizing all 8 CPU cores for offloaded weights. `xhigh` (`17/18`) again did not beat `high` (`18/18`).
- **`2026-12-10` — v1.2 (First community NVIDIA GPU benchmarks):**
  - Added verified community benchmarks on headless `NVIDIA RTX 4070 Ti (12 GiB VRAM)`: `llama.cpp` (`Q5_K_M`, `q8_0` KV, `draft=2`, `+15–16%` up to `262K` context, `100/100` code checks) and `Strata` CUDA (`UD-IQ4_XS`) vs `Ollama` (`Q5_K_M`) showing a `4.5×` decode speedup (`36.8 → 166.1 tok/s`) and `17.3×` faster `110K` prefill (`336.2 s → 19.4 s`) alongside the honest quality trade-off of `UD-IQ4_XS` (`15/18` vs `18/18`).
- **`2026-12-09` — v1.1 (Bilingual EN/RU edition):**
  - Added full English documentation at repo root (`README.md`, `benchmarks/summary_tables.md`, `run_recipes.txt`, `text_repair_recipe.txt`) alongside complete Russian versions (`*.ru.*`) with one-click language switchers.
- **`2026-12-09` — v1.0 (Episode B1 initial release):**
  - Added 4 verified launch recipes (`trymirai/uzu 0.7.11`, `Splash 1.7.6`, `llama.cpp b13056`, `Ollama 0.40.21`).
  - Published complete benchmark tables (`rebenchmark-2026-12-08` `N=5` `2,048` tok + 6-engine suite `Exp 02 / Exp 05`), `uzu` prefix-cache audit (closed PR `#1398` + open Issue `#1411`), KV quantization / Smart Zone `145.5K` / Dec 7 MTP / `LPFchan v3.2` / `Inkling-2-Mini` / `Loop4-HC` / `Strata Metal 0.1.75.2` tests.
  - Added verified strict v2 text-repair prompt (`text_repair_recipe.txt`) with the v1 silent-corruption example ("cents → kopecks") and verified v2 `diff`.

---

**YouTube:** [Vitaly Yushkevich | Modern SWE & AI](https://www.youtube.com/@yushkevichv_swe) · **License:** [MIT](LICENSE)
