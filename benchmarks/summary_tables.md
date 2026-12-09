# Full Benchmark Tables: `Qwen4-35B-A3B` on Apple Silicon

> 🌐 **English** | **[Русский](summary_tables.ru.md)** · [← Back to README.md](../README.md)
>
> All numbers come directly from primary experiment logs (`Exp 02`, `Exp 05`) and the independent verification run (`rebenchmark-2026-12-08`).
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
