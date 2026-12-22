# Full Benchmark Tables: `Qwen4-35B-A3B` on Apple Silicon

> 🌐 **English** | **[Русский](summary_tables.ru.md)** · [← Back to README.md](../README.md)
>
> All numbers come directly from primary experiment logs (`Exp 02`, `Exp 05`), `rebenchmark-2026-12-08` (`N=5`), `rebenchmark-2026-12-10` (`N=3` + Harbor `core_6` `single_run (N=1)`), `Exp 07` (`2026-12-14`), `Exp 08` (`2026-12-14`), and `Exp 09` (`2026-12-20`).
> **Comparability rule:** series with different output lengths (`2,048` tok vs `150–256` tok), different memory metrics (`phys_footprint`, `RSS`, `ollama ps size_vram`, `Splash engine_peak`), and different units (`GiB` vs `GB`) are explicitly labeled and never mixed.

---

## 1. Test Bench & Model Architecture

- **Machine:** Apple MacBook Pro M5 Pro, **48 GiB Unified Memory**, `macOS 27.0.1` (`26A434`).
- **Target inference memory budget:** **`28 GiB`** (`--max-memory 28G` in Splash, `--memory-guard-gb 28` in oMLX), leaving headroom for macOS, IDE, Docker, and browser.
- **Model:** `Qwen4-35B-A3B` — MoE **35B total / 3B active** per token:
  - **40 layers:** `30× Gated DeltaNet` (fixed-size state, does not grow with context length) + only **`10× QSA`** (full attention layers where the KV cache actually grows).
  - **`PLE` table (`11.52 GB` on disk):** in `llama.cpp b13056`, `-lzm auto` is enabled **by default** and reads needed rows of eligible tensors on demand via `mmap`; in `oMLX`, `qwen4_ple_ssd_offload=true` handles SSD offload.
- **License of `trymirai/Qwen4-35B-A3B-M` (`Mirai-M`, `31.54 GB`):** the HuggingFace card lists `license: apache-2.0` — this covers the weights package, not the `uzu` binary.

---

## 2. Paired `rebenchmark-2026-12-08` Series (Long Generation `2,048` tok, `thinking=off`, `N=5`)

| Runtime Stack | `2K` Cold TTFT / Decode | `32K` Cold TTFT / Decode | `64K` Cold TTFT / Decode | `120K` Cold TTFT / Decode | Memory (exact metric) |
|---|---|---|---|---|---|
| **`Ollama 0.40.21`** (`qwen4:latest`, `nvfp4`) | `2.15 s` / **`57.2 tok/s`** (`ctx=40K`) | `23.61 s` / **`57.3 tok/s`** (`ctx=40K`) | `50.22 s` / **`50.6 tok/s`** *(1 run → **stopped `30.0 GiB > 28`**)* | Skipped (`>28 GiB` at `64K`) | `phys_footprint`: `26.0` (`2K`) → `28.0` (`32K`) → **`30.0 GiB`** (`64K`) |
| **`Splash 1.7.6`** (`UD-Q4_K_M` + DFlash2, `int8`, `all`) | `0.75 s` / **`108.5 tok/s`** | `17.64 s` / **`110.5 tok/s`** | `36.22 s` / **`112.1 tok/s`** | `71.30 s` / **`109.4 tok/s`** | `phys_footprint`: **`25.0 GiB`** (all buckets) |
| **`trymirai/uzu 0.7.11`** (`Mirai-M` 4-bit, `Apache-2.0`) | `0.60 s` / **`130.8 tok/s`** | `10.14 s` / **`129.8 tok/s`** | `20.94 s` / **`137.5 tok/s`** | `39.61 s` / **`133.7 tok/s`** | `phys_footprint`: **`22.0–23.0 GiB`** (`RSS 5.3 GiB`) |

### Separating Peak Speeds by Workload Type (`uzu 0.7.11`)

| Workload Type | Measured Speed | Context / Output | Why These Cannot Be Mixed |
|---|---:|---|---|
| **Sustained fresh text generation (`N=5`, `thinking=off`)** | **`130–138 tok/s`** (peak **`148.96 tok/s`**) | `2,048` output tok (`120K_r4`) | Honest baseline for sustained fresh text/code generation |
| **Short JSON/code (`Exp 05`)** | `212.2 tok/s` | `197` output tok (`2K`) | Short structured output with high speculation hit rate |
| **Copy-heavy text editing (`text_edit_strict`)** | `312.72 tok/s` | `1,207` output tok (`7.49 tok/spec_pass`) | Mostly copying the input text — not fresh code generation speed |
| **Short tool call** | `480.84 tok/s` | `16` output tok (`0.031 s`) | Client-side short-buffer burst, not sustained decode |
| **Server-side prefill `uzu` (main series)** | `3,158–3,295 tok/s` (peak **`3,368.2 tok/s`**) | `32K_r1` (`33,277` prompt tok) | From server log; short `1,430`-tok prompt hit `3,475.1 tok/s`; earlier `3,906.5` was client-side TTFT estimate |

---

## 3. Historical 6-Engine Suite (`Exp 02 / Exp 05`: Short JSON `150–256` tok + `3` Go/Laravel Tasks)

| Engine | `2K` Decode (short) | `64K` TTFT / Decode | `120K` inside `28 GiB` budget | 3 Go+Laravel tasks (`3/3 PASS`) |
|---|---:|---|---|---:|
| 1. `Ollama 0.40.21` (`qwen4:latest`) | `60.2 tok/s` (`26 GiB` `phys_footprint`) | `44.4 s` / `62.5 tok/s` (**`29.0 GiB` fp > 28**; `ollama ps` `24.92 GiB`) | Exceeded `28 GiB` already at `64K` | **`152.9 s`** |
| 2. `llama.cpp b13056` (`UD-Q4_K_M`, `f16` KV) | `50.0–52.3 tok/s` | `72.5–95.4 s` / `36.8–45.3 tok/s` | `158.2 s` (buffers `11.0 GiB` `f16` / `7.2 GiB` `q8_0`) | `101.0 s` |
| 3. `oMLX 0.8.5` (`oQ4e-mtp`, `bf16→affine4`) | `85.3 tok/s` | `28.5→27.4 s` / `66.0→71.1 tok/s` (`26 GiB` fp) | **ABORT** (`30.9 GB` `bf16` / `28.5 GB` (`~26.5 GiB`) `tq4` > internal guard `27.2 GB` (`~25.3 GiB`)) | `102.0 s` |
| 4. `Strata Metal` (`Balanced 22.64 GB` + MTP `--spec 2`) | `87.7–92.8 tok/s` | `52.5 s` / `74.8 tok/s` | **PASS:** `97.5–111.0 s` · `76.9–81.3 tok/s` (`~23 GiB` total / `13 GiB` priv) | `112.7 s` |
| 5. `Splash 1.7.6` (`UD-Q4_K_M` + DFlash2, `int8`) | `149.0 tok/s` | `30.08 s` / `164.8 tok/s` (`24.93 GiB` `engine_peak`) | **PASS:** `60.0–68.9 s` · `124.9–148.7 tok/s` (`24.71–26.52 GiB` `engine_peak`) | **`77.8 s`** (`1.97×` vs Ollama) |
| 6. `trymirai/uzu 0.7.11` (`Mirai-M` 4-bit) | `212.2 tok/s` (`197` tok, `21 GiB` fp) | `17.23 s` / `188.8 tok/s` (`22 GiB` fp) | **PASS:** `33.14 s` · `175.1 tok/s` (`23.0 GiB` fp) | **`63.0 s`** (`2.43×` vs Ollama) |

- **Single-task breakdown on `go/research-fix`** (13-file Go service with 3 bugs verified via `go test -race`, all `PASS`):
  - `Ollama 0.40.21`: **`83.8 s`**
  - `Splash 1.7.6`: **`41.4 s`** (`2.02×` faster than Ollama)
  - `trymirai/uzu 0.7.11`: **`30.2 s`** (`2.77×` faster than Ollama)

---

## 4. `uzu 0.7.11` Prefix-Cache Audit, PR `#1398` / Issue `#1411` & Client `tools`

| Scenario | Result | Details |
|---|---|---|
| **Normal completed agent turns in `uzu 0.7.11`** (`21` continuations) | **`0 / 21` full resets** | Warm TTFT **`0.139–1.074 s`**; closed `<|im_end|>` allows fast path `try_append` (`continuation.rs:28`) to keep exact token IDs |
| **Replies truncated at `max_tokens=2048` in `uzu 0.7.11`** (`finish_reason=length`, `20` continuations) | **`7 / 20` full resets** | `5/7` — template `trim` stripped trailing newlines/spaces (`OK\n\n` → `OK`); `2/7` — BPE re-tokenized identical text differently (`"R"+"Lock"` → `"RL"+"ock"`, dropping `126,717` tok; `VIP` `[53,3191]` → `[95389]`). At `64K`: median warm TTFT `21.26 s` (`3/5`); at `120K`: `39.8–40.2 s` (`2/5`) vs `0.30–0.51 s` on hit |
| **PR [`trymirai/uzu#1398`](https://github.com/trymirai/uzu/pull/1398)** *(closed without merging)* | **Closed ahead of module rewrite** | Controlled repro (`Mirai-M`, ~`125K`, truncated `text-only` reply): warm TTFT **`35.138 → 0.368 s`** (`0 → 124,779` cached tok), 3-turn dialog **`70.079 → 42.151 s`** (`-39.9%`, `1.66×`, identical replies). Boundary: unmodified truncated `text-only` replies only; no overall speedup on reasoning-heavy Go-proxy runs (`116.4 / 215.9 s` vs `220.1 / 204.2 s`). Maintainer `uuuvn` closed PR ahead of a full module rewrite |
| **Issue [`trymirai/uzu#1411`](https://github.com/trymirai/uzu/issues/1411)** | **Open** | Minimal reproduction of the truncated-reply prefix-cache reset for the rewritten module architecture |
| **Dynamic `tools` added starting on turn 2** (`Exp 05`, Block 2) | **`99.5–100%` cache wipe** | `hit = 0.0%` in `llama.cpp` and `oMLX`, `0.3–0.6%` in `Splash` → `60–160 s` full `120K` re-prefill |

---

## 5. KV-Cache Quantization & Smart Zone (`Exp 05`, Blocks 2 & 3)

### KV-Cache Quantization

| Engine | Context | KV Mode | Speed / Memory | Notes |
|---|---|---|---|---|
| **`Splash 1.7.6`** | `64K` | `bf16` → **`int8` (default)** | `129.2 → 164.8 tok/s` (**`+27.5%`**), `26.17 → 24.93 GiB` (`engine_peak`) | Saves `1.25 GiB` and speeds up decode; at `120K`: `148.7` vs `142.4 tok/s`, `26.52 GiB` (`engine_peak`) |
| **`llama.cpp b13056`** | `120K` | `f16` → **`q8_0`** → `q4_0` | KV+compute buffers: `11.00` (`53.07 tok/s`) → **`7.20 GiB` (`-34.5%`, `53.63 tok/s`)** → `5.21 GiB` (`-52.6%`, `49.14 tok/s`, `-7.4%`) | Across all 9 cells (`32K/64K/120K`): `5/5` tagged bug extraction (`BUG 1/2/3`), `4/4` tool-calling schema check without execution, `0` `<think>` loops |
| **`oMLX 0.8.5`** | `32K` / `120K` | `bf16`, `affine8`, `affine4`, `turboquant4` | At `32K`: `affine4` `65.8 → 80.4 tok/s`. At **`120K`**: **ABORT** across all 4 modes (`28.5–31.6 GB` > internal guard `27.2 GB` ≈ `25.3 GiB`) | In Qwen 4, KV grows only in `10/40` QSA layers — compressing KV alone could not bring memory under `oMLX`'s internal threshold |

### Smart Zone (`go/research-fix` buried inside unrelated services & JSON logs, `Splash int8`, `N=3`)

| Context Volume | Result (`N=3`) | Turns / Tool Calls | Cold TTFT | Warm TTFT | `engine_peak` RAM | Loops |
|---|---:|---|---:|---:|---:|---:|
| **`19,057` tok** | `3/3 PASS` | `9` / `16` | `7.53 s` | `0.412–0.529 s` | `<= 27.05 GiB` | `0` |
| **`77,199` tok** | `3/3 PASS` | `8` / `16` | `33.28 s` | `0.412–0.529 s` | `<= 27.05 GiB` | `0` |
| **`145,479` tok** | `3/3 PASS` | `9` / `16` | `66.63 s` | `0.412–0.529 s` | **`27.05 GiB`** | `0` |

> **Scope boundaries:** `Smart Zone` measures noise resilience on one agentic coding task with file-re-read tools and a clear failing test log; `5/5 JSON` in the KV matrix checks fields of one tagged reply, and `4/4 tool-calling` checks schema validity without execution. This does **not** claim "zero quality degradation at `145K` on arbitrary open-ended prose without tools."

---

## 6. Paired Checks of Popular Speed Tips (`rebenchmark-2026-12-08`, `N=5` / `N=3`)

### `Splash --verify-rows all` vs `auto` (`N=5` paired, `2,048` tok)

| Context Bucket | Median Paired Decode Gain (`all / auto`) | Total Request Wall Time (`wall_ratio`) | Verdict |
|---|---:|---:|---|
| `2K` | **`+2.8%`** (spread `0.885..1.184`) | `0.963` | Single-run `+43%` claim did not reproduce |
| `32K` | **`+3.5%`** | `0.981` | Marginal total wall-time gain |
| `64K` | **`+3.0%`** | `0.972` | Marginal total wall-time gain |
| `120K` | **`+10.2%`** | **`1.019`** (`~2%` slower) | Decode slightly faster, full request slightly slower in median |

### `llama.cpp` `draft=none / 2 / 4` & December 7 MTP Patch (`rev 252c8a4e`, `SHA256` verified)

| Check | Setting / Branch | Decode (median) | Acceptance / Notes |
|---|---|---:|---|
| Pre-patch MTP, `64K` (`N=5` paired) | `draft=none` / **`draft=2`** / `draft=4` | `40.10` / **`59.81`** / `47.32 tok/s` | `draft=2` is the best starting point; `draft=4` still beat `none` |
| Dec 7 MTP patch, `2K` (`N=3`) | `old draft=2` → `updated draft=2` | `55.39` → **`59.44 tok/s`** (`~+6%`, spread `-2%..+11%`) | `updated draft=3`: `55.93`, `updated draft=4`: `52.71 tok/s` |
| Dec 7 MTP patch, `64K` (`N=3`) | `old draft=2` vs `updated draft=2` | `63.45` vs **`63.22 tok/s`** | Acceptance rose **`69.3% → 78.2%`**, but end-to-end `tok/s` on Mac stayed flat (`updated draft=4`: `64.97`, `none`: `45.02`) |
| Patch effect on text & Russian output | `6/6` `draft=2` pairs (`2K`+`64K`) + `3/3` Russian texts | **Byte-for-byte identical** | Main weights are untouched; stray foreign insertions in Russian remained identical |

---

## 7. Non-English (Russian) Text & Alternative Builds

| Check / Build | Memory (exact metric) | Speed / Time | Outcome & Caveats |
|---|---|---|---|
| **`LPFchan v3.2` LoRA** (`17.67 MiB`, `llama.cpp`, `MTP off`, `scale=1.0`) | Within baseline `llama.cpp` | — | A/B on `5` Russian texts/docs: mixing appeared in **`3/5`** without adapter and **`4/5`** with adapter (`assumed`, `modificar`, `Prevents`, `Side-эффекта`, `Provвайдер`). Small sample, did not fix the issue |
| **Strict second-pass edit `v2`** ([`text_repair_recipe.txt`](../text_repair_recipe.txt)) | Same running engine | 1 extra request | **`6/6`** preserved all numbers, currency (`cents`), and field names (v1 on control `uzu r2` silently turned `10,000 cents` into kopecks and translated field names). Does not fix factual errors in the draft |
| **`Inkling-2-Mini-oQ4e-mtp`** (`16 GB` in `oMLX`) | **`18–23 GiB`** `phys_footprint` | **`428.6 s`** (`2.82×` slower than `Qwen4 Splash` `152.2 s`) | `8/8` Go+Laravel in `pi-guard` (viable fallback for `24–32 GiB` Macs), but `0/3` on Go Proxy (`533–541 s`, loop on `r2`) and `4/7` on Dirty SQL |
| **`Loop4-HC-v3.0`** (`34.8 MB` BF16 sidecar in `loop4hc-mlx`) | **`36 GiB`** `phys_footprint` / `37.66 GB` `peak MLX` (`>28 GiB`) | **`-48.0%`** decode (`53.54 → 27.85 tok/s`), **`+77.7%`** wall-time on Dirty SQL (`130.15 → 231.27 s`/Q) | Without `PLE` SSD offload, blew past the `28 GiB` budget; Dirty SQL rose `3/6 → 5/6` (`-12.1%` tokens), Go Proxy stayed `0/3` |
| **`Strata Metal`** (`Balanced 22.64 GB` + PLE-Q4 + MTP) | `~22.2–24.5 GiB` total / `10–14 GiB` priv (`120K` under `28 GiB` on `48 GiB` Mac) | `74.8–92.8 tok/s`, `112.7 s` on 3 tasks (`3/3`), `10/12` on Dirty SQL | **CLI bug found in `Strata Terminal 0.1.75.2`:** `--loop on` and `--kv q4_0` print in the startup banner but are silently dropped before reaching `strata-q4-lite 0.1.75.1`. `Balanced 22.6 GB` was not tested on a `16 GiB` Mac |

---

## 8. Re-benchmark `2026-12-10`: Upgraded Engines (`N=3` + Harbor `core_6` `single_run (N=1)`)

> Separate dated run after upgrades (`Splash 1.8.0`, `trymirai/uzu 0.7.13`, `oMLX 0.8.6rc1`), preserving `2026-12-08 (N=5)` untouched. Client `TTFT` and `TTFA` (`first_visible_s`) are logged separately; `HTTP 200` empty responses and aborts remain in the denominator (`ok/attempts`).

### 8.1. Speed & Memory (`2026-12-10`, `N=3`, `2,048` output tok, `thinking=off`)

| Runtime Stack (`2026-12-10`) | Bucket | `ok/att` | Cold TTFT (s) | Cold TTFA (s) | Sustained Decode `tok/s` (med, min..max) | Warm TTFT (s) | Warm `cached_tokens` | Memory (Footpr. / RSS / Engine Peak) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `Splash 1.8.0` (`UD-Q4_K_M` + Inco DFlash2, `int8`) | `2K` | 3/3 | `0.76` (`0.70..0.82`) | `0.76` | **`113.76`** (`98.28..118.07`) | `0.908` (`0.855..0.924`) | `1,856` (`46.94%`) | `25.00` fp / `1.30` RSS / `24.73` eng GiB |
| `Splash 1.8.0` (`UD-Q4_K_M` + Inco DFlash2, `int8`) | `32K` | 3/3 | `16.14` (`13.79..17.15`) | `16.14` | **`120.16`** (`102.78..127.25`) | `0.933` (`0.887..0.959`) | `33,280` (`94.07%`) | `24.00` fp / `1.00` RSS / `24.73` eng GiB |
| `Splash 1.8.0` (`UD-Q4_K_M` + Inco DFlash2, `int8`) | `64K` | 3/3 | `29.89` (`27.88..33.73`) | `29.89` | **`122.11`** (`117.57..133.35`) | `0.993` (`0.937..1.017`) | `66,336` (`96.94%`) | `25.00` fp / `1.19` RSS / `24.73` eng GiB |
| `Splash 1.8.0` (`UD-Q4_K_M` + Inco DFlash2, `int8`) | `120K` | 3/3 | `58.55` (`58.47..68.93`) | `58.55` | **`116.36`** (`112.07..120.01`) | `1.041` (`1.002..1.080`) | `124,672` (`98.35%`) | `25.00` fp / `1.53` RSS / `24.73` eng GiB |
| `Splash 1.8.0` (`UD-Q4_K_M` + Inco DFlash2, `nvfp4`) | `64K` | 3/3 | `36.12` (`29.51..36.28`) | `36.12` | **`109.66`** (`108.45..112.43`) | `1.057` (`1.029..1.069`) | `66,336` (`96.94%`) | `25.00` fp / `1.59` RSS / `24.18` eng GiB |
| `Splash 1.8.0` (`UD-Q4_K_M` + Inco DFlash2, `nvfp4`) | `120K` | 3/3 | `69.25` (`67.18..71.44`) | `69.25` | **`113.42`** (`108.43..116.11`) | `1.081` (`1.056..1.125`) | `124,672` (`98.35%`) | `25.00` fp / `1.25` RSS / `24.18` eng GiB |
| `trymirai/uzu 0.7.13` (`Mirai-M` 4-bit, `0.21.0`) | `2K` | 3/3 | `1.06` (`0.60..2.77`) | `1.06` | **`112.86`** (`110.21..121.44`) | `0.343` (`0.177..0.396`) | `3,928` (`99.29%`) | `21.00` fp / `4.66` RSS GiB |
| `trymirai/uzu 0.7.13` (`Mirai-M` 4-bit, `0.21.0`) | `32K` | 3/3 | `10.26` (`9.15..10.98`) | `10.26` | **`120.56`** (`117.23..129.30`) | `0.233` (`0.173..0.369`) | `35,339` (`99.92%`) | `22.00` fp / `4.64` RSS GiB |
| `trymirai/uzu 0.7.13` (`Mirai-M` 4-bit, `0.21.0`) | `64K` | 3/3 | `21.04` (`20.58..21.91`) | `21.04` | **`127.88`** (`126.74..130.04`) | `0.264` (`0.190..22.468`) | `68,414` (`0..68,433`) | `22.00` fp / `4.67` RSS GiB |
| `trymirai/uzu 0.7.13` (`Mirai-M` 4-bit, `0.21.0`) | `120K` | 3/3 | `40.91` (`40.36..45.05`) | `40.91` | **`126.90`** (`123.19..128.64`) | `40.731` (`0.555..43.987`) | `0` (`0..126,717`) | `22.00` fp / `4.70` RSS GiB |
| `oMLX 0.8.6rc1` (`oQ4e-mtp` + DFlash2, `bf16`) | `2K` | 3/3 | `1.22` (`1.22..2.15`) | `1.22` | **`80.77`** (`72.21..88.17`) | `1.318` (`1.208..1.509`) | `2,048` (`51.77%`) | `23.00` fp / `3.39` RSS GiB |
| `oMLX 0.8.6rc1` (`oQ4e-mtp` + DFlash2, `bf16`) | `32K` | 3/3 | `14.73` (`14.51..15.31`) | `14.73` | **`74.53`** (`71.15..75.20`) | `0.637` (`0.613..0.751`) | `34,816` (`98.44%`) | `25.00` fp / `3.77` RSS GiB |
| `oMLX 0.8.6rc1` (`oQ4e-mtp` + DFlash2, `bf16`) | `64K` | 3/3 | `31.03` (`29.08..32.85`) | `31.03` | **`72.61`** (`71.18..72.93`) | `1.159` (`1.127..1.168`) | `67,584` (`98.75%`) | `26.00` fp / `3.58` RSS GiB |
| `oMLX 0.8.6rc1` (`oQ4e-mtp` + DFlash2, `bf16`) | `120K` | 3/3 | `91.07` (`90.04..96.27`) | `91.07` | **`68.39`** (`60.50..72.35`) | `3.034` (`2.650..3.496`) | `124,928` (`98.55%`) | `27.00` fp / `2.55` RSS GiB |
| `oMLX 0.8.6rc1` (`oQ4e-mtp` + DFlash2, `affine4`) | `64K` | 3/3 | `32.21` (`30.47..32.26`) | `32.21` | **`70.70`** (`62.98..74.09`) | `1.312` (`1.040..2.915`) | `67,584` (`65,536..67,584`) | `26.00` fp / `2.58` RSS GiB |
| `oMLX 0.8.6rc1` (`oQ4e-mtp` + DFlash2, `affine4`) | `120K` | 3/3 | `85.39` (`84.78..88.99`) | `85.39` | **`67.47`** (`62.93..72.26`) | `2.768` (`2.549..3.398`) | `124,928` (`98.55%`) | `27.00` fp / `2.50` RSS GiB |

### 8.2. 3 Go+Laravel Tasks (`pi --thinking high`) & Harbor `core_6` (`pi --effort high`, **`single_run (N=1)`**)

> Evidence level for Harbor `core_6`: **`single_run (N=1)`**, strictly comparing the 3 upgraded engines under fixed `pi-high`.

| Engine (`2026-12-10`, `pi-high`) | Go+Laravel (`3` tasks) | `go/filter` | `go/research-fix` | `laravel/retry` | Harbor `core_6` (`single_run (N=1)`) | Med. `agent_exec` (`core_6`) | Max `phys_footprint` (GiB) |
|---|---|---|---|---|---|---:|---:|
| `Splash 1.8.0` (`int8`) | **3/3 PASS · `82.3s`** | `26.2s` (`9` tc) | `34.8s` (`10` tc) | `21.3s` (`9` tc) | **4/6** (`1` timeout, `2` errors) | `88.7s` (`1,064.4s` sum) | `25.00` |
| `trymirai/uzu 0.7.13` (`0.21.0`) | **3/3 PASS · `65.8s`** | `18.2s` (`10` tc) | `29.3s` (`13` tc) | `18.2s` (`9` tc) | **5/6** (`1` timeout, `1` error) | `174.6s` (`1,253.7s` sum) | `21.00` |
| `oMLX 0.8.6rc1` (`DFlash2`) | **3/3 PASS · `101.5s`** | `23.8s` (`8` tc) | `49.8s` (`9` tc) | `27.9s` (`10` tc) | **4/6** (`2` timeouts, `2` errors) | `183.1s` (`1,355.5s` sum) | `24.00` |

| Harbor `core_6` Task (`single_run (N=1)`) | `Splash 1.8.0` | `trymirai/uzu 0.7.13` | `oMLX 0.8.6rc1` |
|---|---|---|---|
| `fix-git` | **PASS** (`27.0s`) | **PASS** (`34.9s`) | **PASS** (`55.8s`) |
| `git-leak-recovery` | **PASS** (`25.9s`) | **PASS** (`27.9s`) | **PASS** (`33.5s`) |
| `cobol-modernization` | **FAIL** (`450.0s`, `AgentTimeoutError`) | **FAIL** (`450.0s`, `AgentTimeoutError`) | **FAIL** (`450.0s`, `AgentTimeoutError`) |
| `sqlite-db-truncate` | **PASS** (`103.0s`) | **PASS** (`206.3s`) | **PASS** (`211.1s`) |
| `polyglot-c-py` | **PASS** (`384.2s`) | **PASS** (`391.6s`) | **PASS** (`155.1s`) |
| `cancel-async-tasks` | **FAIL** (`74.3s`) | **PASS** (`142.9s`) | **FAIL** (`450.0s`, `AgentTimeoutError`) |

### 8.3. Engine Audits & `Errata / Updates` (`2026-12-10`)

- **`uzu 0.7.13` (`backend 0.21.0`):** breaking Layer 1 `ngram_embedding` format change (`IntSpec` `scales/weights/zero_points` → `records`; Dec 8 weights fail to load). On length-truncated `2,048`-tok turns, `cached_tokens == 0` reproduced in **`3/12`** warm runs (`64K_r3`, `120K_r1`, `120K_r3` `[e3f1b92e]` `"R"+"Lock"` → `"RL"+"ock"`, `126,732` tok discarded; `6` log line hits across `engine_logs` & `mirai/server/logs`), while Harbor runs had **`0`** `Reprefill` events.
- **`oMLX 0.8.6rc1`:** `"as a batched drafter, draft="` verified in `3/3` logs (`0` fallback errors); `adaptive_prefill_throttle` enabled `120K` `PASS` (`3/3`) in both `bf16` and `affine4` (`27.0 GiB` fp).
- **`Splash 1.8.0`:** GGUF revision updated (`85a51187d937` → `3260a77d6f04`) + `incoai/Qwen4-35B-A3B-DFlash2` (`c5a9152602aa`); `nvfp4` cut `engine_peak` to `24.18 GiB` vs `24.73 GiB` (`int8`) at slower `120K` cold TTFT (`69.25s` vs `58.55s`).
- **`llama.cpp b13156` (`2026-12-10`):** upstream added `qwen4exp` PLE depthwise conv (`#34164`) and QSA K/V (`#33007`) for CUDA/Vulkan; our baseline was `b13056` and Metal on `b13156` was not re-measured *(updated via `b13171` check in Section 9)*.

---

## 9. Additional Boundary Tests (`2026-12-11`, `M5 Pro 48 GiB`)

> Artifacts: `experiments/05-qwen4-max-tuning/outputs/boundaries_2026_12_11/summary.json`. Baseline `2026-12-08 (N=5)` and `2026-12-10 (N=3)` series are untouched. Strictly `1` inference engine loaded at a time.

### 9.1. `24 GB Mac` Lower Bound, GUI Cost & `48 GB Mac` Upper Bound

| Test & Stack (`2026-12-11`) | `2K` TTFT / Decode | `32K` Cold TTFT / Decode | `64K` Cold TTFT / Decode | Warm TTFT | Memory (`phys_footprint` / RSS) | Go+Laravel (`pi-high`) / Dirty SQL |
|---|---|---|---|---|---|---|
| **A1:** `LookAtMyQuant-14.7GB` (`lamq 0.7.0`, `--mtp --global-kv q8_0 --ple-ram-mb 0`, `N=2`) | `11.65 s` / `36.6 tok/s` | `242.88 s` / `40.7 tok/s` | `519.36 s` / `39.3 tok/s` | `14.65 s` (`32K`) | `19.0–25.0 GiB` fp / `3.41 GiB` RSS | **3/3** (`246.9 s`) / **7/7** (`611.4 s`, `0` loops) |
| **A2:** `Splash 1.8.0` + `UD-Q2_K_XL` (`--max-memory 18G --kv-format int8` + DFlash2, `N=2`) | `0.87 s` / `127.5 tok/s` | `16.36 s` / `121.4 tok/s` | `32.55 s` / `126.5 tok/s` | `0.49–0.92 s` | **`16.0–17.0 GiB`** fp / `2.32 GiB` RSS | **3/3** (`70.2 s`) / **6/7** (`133.7 s`, `q4` miss) |
| **A2:** `Splash 1.8.0` + `UD-IQ3_XXS` (`--max-memory 18G --kv-format int8` + DFlash2, `N=2`) | `0.85 s` / `119.5 tok/s` | `15.38 s` / `130.0 tok/s` | `34.00 s` / `122.1 tok/s` | `0.92–0.95 s` | **`16.0–17.0 GiB`** fp / `2.32 GiB` RSS | **3/3** (`78.3 s`) / **6/7** (`165.0 s`, `q4` miss) |
| **B:** `LM Studio` (`llama.cpp@2.86.1`, `b12973`, `UD-Q4_K_M`, `mmap+mlock`, `f16` KV, `N=3`) | `2.84 s` / `52.2 tok/s` | — | `78.85 s` / `51.2 tok/s` | `0.27–0.30 s` | `5.65–11.00 GiB` fp / `24.3–25.1 GiB` RSS | **3/3** (`151.5 s`, `1.84×` slower vs Splash) / — |
| **C:** `kapitsa 0.2.45` + `Qwen3.8-Flash-Next 180B Q2_0` (`NI_EXPERT_CAP=0.75`, `--mem-budget 41.5`, `N=1`) | `2.91 s` / `30.2 tok/s`* | `55.64 s` / `28.8 tok/s`* | `115.07 s` / `28.6 tok/s`* | — | `17.0–20.0 GiB` fp / `11.0–12.0 GiB` RSS | **3/3** (`750.0 s`) / **6/7** (`1,286.9 s`, `q5` miss) |

*\* Note for Test C: on the `2K/32K/64K` synthetic runs, `reasoning_effort="off"` left `thinking: on` in `kapitsa`, so all `2,048` output tokens went into reasoning (`empty_answer_200`); decode throughput reflects those `2,048` reasoning tokens, while coding/SQL quality was verified under `high` reasoning. Under `16.8 GB` live free RAM without `sudo sysctl`, `expert store` auto-capped to `10.94 GB` (`32%` of experts resident, `15,972.9 GB` total SSD expert reads). In Test B, `LM Studio MLX` (`oQ4e-mtp`) refused to load under default resource guardrails; `Unsloth Studio` was not installed (wraps `llama-server`).*

### 9.2. Test D — Fresh `llama.cpp b13171` (Metal) & `Splash 1.8.0` Context Retention

- **`llama.cpp b13171` (`UD-Q4_K_M`, `q8_0` KV, `draft-mtp d=2`, `N=3`):**
  - `2K`: cold TTFT **`2.851 s`** (`2.656..3.171`), decode **`59.25 tok/s`** (`55.09..63.18`), warm **`0.248 s`**, `7.43 GiB` fp / `3.87 GiB` RSS.
  - `64K`: cold TTFT **`88.445 s`** (`83.743..93.086`), decode **`57.58 tok/s`** (`57.31..60.01`), warm **`0.290 s`**, `7.96 GiB` fp / `4.21 GiB` RSS.
  - `120K`: cold TTFT **`182.411 s`** (`176.448..184.325`), decode **`51.26 tok/s`** (`49.35..55.99`), warm **`0.326 s`** (`126,731` cached), `9.33 GiB` fp / `4.17 GiB` RSS.
  - Upstream `#34164` / `#33007` did not yield meaningful speedups on Apple Metal over `b13056`.
- **`Splash 1.8.0` context retention (`32K_none`, `32K_high`, `64K_none`, `64K_high` × `int8/int8`, `bf16/exact`, `int8/exact`):** **`12/12` runs = `156/156` checks PASS** (`13/13` each; warm TTFT `0.135–0.212 s`, `33,440–66,752` cached tok, `24.0–26.0 GiB` fp).

---

## 10. External / Community GPU Benchmarks (Not Author's Bench)

| Hardware | Engine & Quant | Context / KV | Reported Result | Source / Status |
|---|---|---|---|---|
| `RTX 3070 8 GB` + `Ryzen 9 5950X` + `30.3 GB` RAM | `Strata 0.2.28` + `Unsloth UD-IQ4_XS` (`native q4exp`, MTP, `xhigh`) | `64K` / `int8` | **`102.1 t/s`** (prefill up to `2,669 t/s`), **`18/18` PASS**, `89.7K` reasoning, `31.5 min` | Reproducible report by [`boolkin`](https://boolkin.github.io/Strata-bench-Qwen4/index.html) (`Ubuntu`, 39 runs / 6 HTML5 games) |
| `RTX 3070 8 GB` + `Ryzen 9 5950X` | `Strata 0.2.28` — official `Compact` (`8.6 GB`) / `Balanced` | `64K` / `int8` | `Compact`: `62.1 t/s`, **`5/14` PASS** (`363.2K` reasoning, `111.7 min`); `Balanced`: `30.2 t/s`, `6/7` PASS | Same source (`boolkin`) |
| `RTX 3060 12 GB` + `32 GB` RAM | `RustingStrata 1.7.0` + `UD-Q4_K_XL` | `240K` / `Q8` | **`41 tok/s`**, cold prefill `622 t/s` | `@pashkov.nn` *(community comment)* |
| `RTX 5070 Ti 16 GB` + `32 GB` RAM | `Strata 0.2.2.9` + `UD-Q4_XS` + `dflash 2` | `512K` | **`160–180 tok/s`** (dipping to `130 tok/s`) | `@underwood_and_glass` *(community comment)* |
| `RX 7900 XTX 24 GB` + `32 GB` RAM | Custom engine vs `Ollama` | — | **`107–115 tok/s`** (vs `45–60` in `Ollama`) | `@alex_shemor` *(community comment)* |
| `AMD Strix Halo` (Windows) | `Unsloth Studio ROCm` + `Q8` | — | **`~40 tok/s`** | `@bali.ilya` *(community comment)* |
| `2× RTX 3090` | `vLLM FP8 + MTP-1`, `PLE FP8` in RAM | — | **`160 tok/s`**, prefill **`6,000 t/s`** | `@250.aslan` *(community comment)* |

---

## 11. `2026-12-14` (`Exp 08`) & `2026-12-20` (`Exp 09`) Updates: `Splash 1.8.1 → 1.9.0` & 3-bit `oQ3h`

> Separate dated series on the same `M5 Pro 48 GiB` (`macOS 27.0.1`, `28 GiB` budget, strictly `1` engine in RAM). The `2026-12-08 (N=5)` and `2026-12-10 (N=3)` baselines remain untouched. `Splash 1.9.0` changed its server log format to `tok/cycle` without legacy `engine_peak` lines, so memory is reported via system `phys_footprint`.

### 11.1. Speed & Memory (`2K–120K`, `2,048` output tok, `thinking=off`, `int8` KV, matched `2026-12-10` inputs)

| Runtime Stack (Series / `N`) | Bucket | Cold TTFT (s) | Client Decode `tok/s` (med, min..max) | Splash Decode | Warm TTFT (s) | Peak `phys_footprint` / notes |
|---|---|---:|---:|---:|---:|---|
| `Splash 1.8.1` Stock `UD-Q4_K_M` (`12-14`, `N=3`) | `2K` | `0.84` | **`96.5`** (`95.6..104.9`) | `97.2` (acc `29.8%`) | `0.14` | `25.0 GiB` fp / `24.75 GiB` eng |
| `Splash 1.8.1` Stock `UD-Q4_K_M` (`12-14`, `N=3`) | `32K` | `17.48` | **`120.1`** (`90.2..128.6`) | `120.9` (acc `37.5%`) | `0.15` | `25.0 GiB` fp / `24.75 GiB` eng |
| `Splash 1.8.1` Stock `UD-Q4_K_M` (`12-14`, `N=3`) | `64K` | `35.30` | **`123.3`** (`118.6..128.0`) | `124.3` (acc `42.8%`) | `0.14` | `25.0 GiB` fp / `24.75 GiB` eng |
| `Splash 1.8.1` Stock `UD-Q4_K_M` (`12-14`, `N=3`) | `120K` | `71.63` | **`126.0`** (`108.4..133.6`) | `127.0` (acc `42.6%`) | `0.15` | `25.0 GiB` fp / `24.75 GiB` eng |
| `Splash 1.9.0` Stock `UD-Q4_K_M`, `fp32` (`12-20`, `N=3`) | `2K` | **`0.65`** | **`112.3`** (`104.8..115.4`) | `114.1` | `0.14` | `25.0 GiB` fp |
| `Splash 1.9.0` Stock `UD-Q4_K_M`, `fp32` (`12-20`, `N=3`) | `32K` | **`15.16`** | **`113.5`** (`109.5..119.6`) | `114.9` | `0.14` | `25.0 GiB` fp |
| `Splash 1.9.0` Stock `UD-Q4_K_M`, `fp32` (`12-20`, `N=3`) | `64K` | **`30.46`** | **`115.9`** (`114.4..117.3`) | `116.9` | `0.19` | `25.0 GiB` fp |
| `Splash 1.9.0` Stock `UD-Q4_K_M`, `fp32` (`12-20`, `N=3`) | `120K` | **`59.57`** | **`118.6`** (`100.6..121.6`) | `119.7` | `0.17` | `25.0 GiB` fp (`-16.8%` TTFT vs 1.8.1) |
| `Splash 1.9.0` Stock `bf16` (`12-20`, `N=2`) | `2K` / `64K` | `0.68` / `33.03` | **`116.8`** / **`109.9`** | `117.8` / `110.7` | — | `24.0 GiB` fp |
| `Splash 1.9.0` Stock `bf16`, pure Go coding (`1,024` tok, `N=3`) | `2K` code | — | **`156.2`** (max `157.9`) | `158.0` (max `159.9`) | — | Separate coding workload (not prose) |
| `oMLX 0.8.6rc2` + `oQ3h` Trellis v2 (`12-14`, `N=3`) | `2K` | `1.23` | **`84.5`** (`76.8..86.8`) | — | `1.40` | `20.0 GiB` fp / `3.7 GiB` RSS |
| `oMLX 0.8.6rc2` + `oQ3h` Trellis v2 (`12-14`, `N=3`) | `32K` | `17.01` | **`80.4`** (`78.5..87.5`) | — | `0.62` | `21.0 GiB` fp / `4.2 GiB` RSS |
| `oMLX 0.8.6rc2` + `oQ3h` Trellis v2 (`12-14`, `N=3`) | `64K` | `34.98` | **`75.8`** (`68.8..85.6`) | — | `1.07` | `22.0 GiB` fp / `3.6 GiB` RSS |
| `oMLX 0.8.6rc2` + `oQ3h` Trellis v2 (`12-14`, `N=3`) | `120K` | `71.95` | **`55.5`** (`42.5..67.8`) | — | `2.57` | `25.0 GiB` fp / `3.2 GiB` RSS |
| `Splash 1.9.0` + `oQ3h` Trellis v2, `28G` (`12-20`, `N=3`) | `2K` | `0.74` | **`117.8`** (`107.7..125.5`) | `118.7` | `0.08` | **`20.0 GiB`** fp (`13,667 MiB` experts) |
| `Splash 1.9.0` + `oQ3h` Trellis v2, `28G` (`12-20`, `N=3`) | `32K` | `16.17` | **`133.8`** (`123.4..149.4`) | `134.8` | `0.08` | **`20.0 GiB`** fp |
| `Splash 1.9.0` + `oQ3h` Trellis v2, `28G` (`12-20`, `N=3`) | `64K` | `34.82` | **`118.6`** (`102.4..130.9`) | `119.5` | `0.11` | **`20.0 GiB`** fp |
| `Splash 1.9.0` + `oQ3h` Trellis v2, `28G` (`12-20`, `N=3`) | `120K` | `66.99` | **`121.2`** (`115.5..136.5`) | `122.2` | `0.09` | **`20.0 GiB`** fp (`2.18×` vs `oMLX`) |
| `Splash 1.9.0` + `oQ3h`, **`18G / 70K`** (cap probe on 48 GiB Mac for `24 GB` target, `N=2`) | `2K` / `64K` | `0.95` / `29.85` | **`106.7`** / **`101.5`** | `107.4` / `102.2` | — | **`17.0`** / **`18.0 GiB`** fp (`81%` experts in RAM; not physical 24 GB Mac) |

### 11.2. Agents (`single_run N=1`), Energy Mode (`N=2`) & Runtime PEFT `--lora`

| Runtime Stack | `pi` 3 tasks (`high` / `low`) | `Dirty SQL` (7Q) | `Go Proxy + PLAN.md` (`low`) | `Cancel/Refund + PLAN.md` (`low`) | Notes |
|---|---|---|---|---|---|
| `Splash 1.8.1` Stock (`12-14`) | `3/3` (`91.6 s`) / `3/3` (`67.5 s`) | — | **10/10** race-clean (`158.3 s`, `16,611`t) | **10/10** race-clean (`61.8 s`, `6,838`t) | Energy `--gpu-share 100/75/50`: `2K` `91.1/78.8/52.6`, `32K` `92.8/78.7/51.9 tok/s`; Runtime `--lora` on routed experts → `rc=1` |
| `Splash 1.9.0` Stock (`12-20`) | `3/3` (`132.5 s`) / `3/3` (`63.8 s`) | — | **10/10** race-clean (`124.8 s`, `13,322`t) | **10/10** race-clean (**`59.9 s`**, `6,755`t) | Combined `PLAN.md` **`20/20`** in **`184.7 s`** |
| `oMLX 0.8.6rc2` + `oQ3h` (`12-14`) | `3/3` (`86.2 s`) / — | **6/7** (`219.0 s`, `q5` miss) | **10/10** race-clean (**`93.5 s`**, `7,461`t) | **10/10** race-clean (`125.7 s`, `8,933`t) | `Harbor core6`: **`4/6 PASS`** (`1,509.4 s`, see 12.2) |
| `Splash 1.9.0` + `oQ3h` (`12-20`) | `3/3` (**`47.9 s`**) / `3/3` (`57.6 s`) | `5/7` (`161.1 s`, `q4,q5` miss) | **10/10** race-clean (`187.7 s`, `19,669`t) | **10/10** race-clean (`87.1 s`, `10,285`t) | RU prose: flagged `3/5` (`3` CJK `环/境/中`, `1` hybrid `аautovacuum`) |

---

## 12. Community Distills, `AtomicChat v6`, `CreeJee Multilingual-Fix` & `Exp 11` Follow-Ups (Unified `llama.cpp b13171`, `single_run N=1`)

> **What each benchmark column below tests:**
> - `intervals` — single-prompt Go interval-merging task verified with `go test -race`.
> - `Go Proxy 1-shot` — write a Go HTTP reverse proxy (per-IP rate limit, circuit breaker, graceful shutdown) from scratch in a single prompt against `10` hidden `-race` tests.
> - `pi` 3 tasks (`high`) — 3 real multi-file bug fixes in Go & Laravel repos (`go/filter`, `go/research-fix`, `laravel/retry`) via the `pi` CLI coding agent.
> - `Dirty SQL (7Q)` — 7 analytical queries on a messy SQLite orders database (integer cents, duplicate webhooks, daily FX rates, soft-deleted orders, QA test accounts, rejected refunds).
> - `PLAN.md (Proxy / Cancel)` — 2 multi-step Go coding tasks (`proxy_with_plan` and `cancel_refund_with_plan`, `10` hidden tests each) given a detailed `PLAN.md`.
> - `Harbor core6` — 6 Docker tasks from Terminal-Bench 2.1 (`fix-git`, `git-leak-recovery`, `sqlite-db-truncate`, `polyglot-c-py`, `cobol-modernization`, `cancel-async-tasks`, `450 s` agent timeout per task).
> - `RU (5 cases)` — 5 Russian technical explanations (`seed=42`), automatically counting CJK character leaks and Cyrillic-Latin hybrid words.

### 12.1. Model Matrix on `llama.cpp b13171` (`-c 131072 -ctk q8_0 -ctv q8_0 -lzm auto --spec-type draft-mtp --spec-draft-n-max 2`)

| Model | `2K` / `64K` Decode | `intervals` (`hi` / `lo`) | `Go Proxy` 1-shot (`hi` / `lo`) | `pi` 3 tasks (`hi`) | `Dirty SQL` (7Q) | `PLAN.md` (`Proxy` / `Cancel`) | RU (5 cases, `seed=42`) | `Splash` |
|---|---|---|---|---|---|---|---|---|
| **Stock `UD-Q4_K_M`** (`Exp 07`) | `64.3` / `66.3 tok/s` | FAIL `8,473`t / **PASS `3,339`t** | `0/10` (`28,672`t) / **`10/10` (`5,996`t, `88.1 s`)** | `3/3` (`141.3 s`) | `5/7` (`298.1 s`) | `hi`: `9/10` / `10/10`; **`lo`: `10/10` / `10/10`** (`30/30` w/ Bare) | `4/5` (`0` CJK, `1` hybrid) | **YES** (`1.9.0`) |
| **Fable-5 Distill** (`Q4_K_M`, `Exp 07`) | `76.1` / `71.5 tok/s` | FAIL / FAIL (`0%` think) | `0/10` / `0/10` (`0%` think) | `3/3` (**`67.1 s`**) | `5/7` (`193.1 s`) | `9/10` (RACE) / `10/10` | `3/5` (**`5` CJK**, `1` hybrid) | **NO** |
| **ukisai/Swift-Qwen4** (`Q4_K_M`, `Exp 07`) | `66.9` / `60.9 tok/s` | **PASS `3,582`t** / FAIL | `1/10` (deadlock) / `0/10` | `3/3` (`114.2 s`) | **`7/7`** (`230.3 s`) | `10/10` / `10/10` (`30/30` w/ Bare) | `4/5` (`0` CJK, `4` hybrids) | **YES** (`1.8.0`: `110.2`) |
| **TableFree** (`Q4_K_XL`, `Exp 07`) | **`78.4`** / **`73.0 tok/s`** | FAIL (`16K`) / FAIL | `0/10` (`28K`) / `0/10` (loop) | `3/3` (`266.0 s`) | `5/7` (`440.5 s`) | — | `2/5` (`2` CJK, `1` hybrid) | **NO** |
| **AtomicChat v6** (no LoRA, `Exp 08`) | `61.4` / — | FAIL / FAIL | `0/10` / `0/10` | `3/3` (`168.5 s`) | `6/7` (`454.4 s`) | — | — | — |
| **AtomicChat v6 + Repair LoRA** (`Exp 08`) | `48.4` / `47.7 tok/s` | FAIL / FAIL | `0/10` (`28K` loop) / `0/10` | `3/3` (`141.3 s`) | `6/7` (`399.9 s`) | `hi`: `10/10` (`lo`: `0/10`) / `lo`: `10/10` | `2/5` (`0` CJK, `2` hybrids) | *not verified* |
| **CreeJee Swift MFix** (`2026-12-20` v2.0, `Exp 09`) | `66.5` / `64.2 tok/s` (`N=1`) | FAIL `3,432`t / FAIL `1,910`t | `0/10` (build fail) / `6/10` (race-clean) | `3/3` (`79.7 s`) | `5/7` (`328.2 s`) | `10/10` (`358.3 s`) / `10/10` (`93.2 s`) | **`0/5` (`0` CJK, `0` hybrids)** | **YES (`1.9.0`: `123.4`/`128.0 tok/s`, `0` CJK/`0` hyb.)** |
| **ukisai/Swift `xhigh`** (`Q4_K_M`, `Exp 11` `12-22`) | `64.0 tok/s` | `xhigh`: **PASS `12,634`t** (`198.0 s`) | `xhigh`: **`10/10`** (`21,790`t, `340.7 s`) · UkisAI `t=1.0`: **`0/10`** (build fail) | — | — | — | — | **YES** (`1.8.0`) |
| **ISTA GSQ-RCO-IQ3_XXS** (`3.25 bpw`, `Exp 11` `12-22`)\*\* | **`69.9` / `70.5 tok/s`** (`17.3–18.4 GiB` RSS) | `hi`/`xh`: FAIL (`16K`) / `lo`: **PASS `10,723`t** (`182.9 s`) | **`0/10`** (`hi` `28K` / `lo` build fail / `xh` `28K`) | **`3/3`** (`107.9 s`) | **`7/7`** (`339.7 s`, all 6 traps) | `lo`: `9/10` (RACE `Test10`, `213.5 s`) / **`10/10`** (`101.1 s`) | **`5/5` (`6` CJK, `0` hybrids)** | **YES (`1.9.0`: `173.5`/`150.5 tok/s`, `18.0 GiB` fp)** |

### 12.2. `Harbor / Terminal-Bench 2.1` (`core6`, `pi`, `single_run N=1`, `450 s` timeout)

| `core6` Task | Stock `hi` (`llama.cpp`) | Stock `lo` (`llama.cpp`) | ukisai/Swift `hi` (`llama.cpp`) | **ukisai/Swift `xhigh` (`Exp 11`)** | Fable-5 (`llama.cpp`) | AtomicChat v6+LoRA (`llama.cpp`) | CreeJee MFix (`llama.cpp`) | `oQ3h` (`oMLX 0.8.6rc2`) | **`ISTA IQ3_XXS` (`Exp 11`)** |
|---|---|---|---|---|---|---|---|---|---|
| `fix-git` | **PASS** `32.9 s` | **PASS** `23.7 s` | **PASS** `17.9 s` | **PASS** `63.0 s` (`3.5K`t) | **PASS** `20.6 s` | **PASS** `35.4 s` | **PASS** `30.3 s` | **PASS** `34.2 s` | **PASS** `54.6 s` (`3.5K`t) |
| `git-leak-recovery` | **PASS** `55.1 s` | **PASS** `18.0 s` | **PASS** `28.7 s` | **PASS** `236.1 s` (`12.5K`t) | **PASS** `14.9 s` | **PASS*** (`450.0 s` timeout) | **PASS** `24.4 s` | **PASS** `68.0 s` | **PASS** `140.6 s` (`8.8K`t) |
| `sqlite-db-truncate` | **PASS** `279.8 s` | **PASS** `164.1 s` | FAIL (`16K` `<think>`) | FAIL (`16K` `<think>`, `35.2K`ch) | FAIL (`0/10` rows) | FAIL (`23K`-char `<think>`) | FAIL (`31,451`-char `<think>`) | FAIL (`35,238`-char `<think>`) | FAIL (`40,982`-char `<think>`) |
| `polyglot-c-py` | **PASS** `125.9 s` | **PASS** `332.6 s` | FAIL (`n=169` loop) | **PASS*** (`450.0 s`, `23.4K`t) | FAIL (`450.0 s`) | **PASS** `245.2 s` | **PASS*** (`450.0 s` timeout) | **PASS** `111.9 s` | **PASS*** (`450.0 s`, `22.4K`t) |
| `cobol-modernization` | FAIL (`450.0 s`) | FAIL (`450.1 s`) | FAIL (`450.0 s`) | FAIL (`450.0 s`, `25.8K`t) | FAIL (`450.0 s`, `191` steps) | FAIL (`450.1 s`) | FAIL (`450.0 s`) | FAIL (`450.0 s`) | FAIL (`450.0 s`, `27.6K`t) |
| `cancel-async-tasks` | FAIL (`5/6`) | FAIL (`5/6`, `450 s`) | FAIL (`5/6`) | FAIL (`0/6`, `450.0 s`) | FAIL (`5/6`) | FAIL (`1/6`) | **PASS** (`6/6`, `142.4 s`) | **PASS*** (`6/6`, `450.0 s` timeout) | **PASS** (`206.2 s`, `11.3K`t) |
| **TOTAL (`core6`)** | **4/6** (`1,094.5 s`, `62.4K`t) | **4/6** (`1,438.6 s`) | **2/6** (`1,193.1 s`, `72.9K`t) | **3/6** (`1,904.8 s`, `100.3K`t) | **2/6** (`995.2 s`) | **3/6** (`1,829.8 s`) | **4/6** (`1,329.8 s`) | **4/6** (`1,509.4 s`) | **4/6** (`1,538.7 s`, `90.4K`t) |

*\* `PASS*`: on `AgentTimeoutError` at `450 s`, Harbor grades the container state; for `CreeJee`, working `/app/polyglot/main.py.c` was already written on step 2 while steps 7–9 tried to remove cosmetic `gcc` warnings; `Swift xhigh` and `ISTA IQ3_XXS` also wrote passing `polyglot-c-py` artifacts before hitting the `450 s` timer.*

*\*\* `ISTA GSQ-RCO-IQ3_XXS` (`14.47 GiB` shard 1) was paired with cached Unsloth `IQ4_NL PLE` (`10.73 GiB` shard 2, `sha256 419b9385...`) for apples-to-apples local memory parity with all EP08 builds (ISTA's card used the `41 GB` `BF16` n-gram table). On `Splash 1.9.0` (`--max-memory 28G --max-context 160K --kv-format int8 --state-format fp32 --verify-rows all` + Inco `DFlash2`): `2K` `TTFT 0.63 s` / **`173.5 tok/s`** (`3.8 tok/cycle`), `64K` `TTFT 23.11 s` / **`150.5 tok/s`** (`4.0 tok/cycle`), peak **`18.0 GiB` `phys_footprint`** (`10.7 GiB` PLE streamed from SSD with `199 MiB` row cache; `12.57 GiB` routed experts resident in RAM).*


