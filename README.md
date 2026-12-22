# Qwen 4 (35B-A3B) on Mac: Which Build to Pick, Engines & Launch Recipes

> 🌐 **English** | **[Русский](README.ru.md)** | ⚡ **[Local AI From Scratch Without Bloat (`Quickstart`)](LOCAL_AI_QUICKSTART.md)**
>
> **Watch the videos (EN & RU audio tracks):** [I Tested 6 Custom Qwen 4 Builds Against the Original](https://youtu.be/Aqkw879y4JE) · [I Made Qwen 4 2.4x Faster on Mac & Fixed Its Biggest Issues](https://youtu.be/f8EtOxqPnBs) · [Free Qwen 4 vs GPT-6](https://youtu.be/f-xJf9gOPDg) — [Vitaly Yushkevich | Modern SWE & AI](https://www.youtube.com/@yushkevichv_swe)

A practical guide to running `Qwen4-35B-A3B` locally on Apple Silicon (`MacBook Pro M5 Pro, 48 GB`): which build to download, which engine fits your Mac's RAM, real strengths and trade-offs, and copy-paste launch commands.

---

## Which Qwen 4 Build Should You Pick? (EP08 + `2026-12-22` Follow-Ups)

All tested builds are licensed **`Apache-2.0`** (commercial use permitted). Speeds below are measured at **`64K` context** on a MacBook Pro M5 Pro (`48 GB`), with prompt reading time (**Prefill**) and token generation speed (**Decode**) shown separately.

| Build | Prefill (`64K`) | Decode | Memory (Mac) | Strengths | Drawbacks & Caveats | When to Pick / Skip |
|---|---:|---:|---:|---|---|---|
| **[Stock Qwen 4](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)** *(4-bit, Splash 1.9.0)* | `30.5 s` | `116 tok/s` *(156 on Go)* | `25 GB` | Most predictable and reliable in real coding, debugging, and terminal tasks; handles both single-prompt and planned work well | Occasional mixed Cyrillic-Latin words in Russian; can drop unit scaling in complex financial SQL; tends to overthink on `high` (start on `low` for routine tasks) | **Default pick for coding** if you have `25 GB` free memory |
| **[ISTA IQ3_XXS](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF)** *(3.25-bit, Splash 1.9.0, follow-up)*¹ | **`23.1 s`** | **`150–173 tok/s`** | **`18 GB`** | Fastest and lightest stack tested (`18 GB` even at `160K` context); matches 4-bit Stock in coding agents, terminal tasks, and complex SQL | Heavy Chinese character bleed in Russian text; fails hard single-prompt coding without a plan/agent; can leave subtle concurrency bugs | **Pick on `24 GB` Macs for coding agents with tests & plans**; **skip** for Russian text or unchecked 1-shot code |
| **[oQ3h](https://huggingface.co/Jundot/Qwen4-35B-A3B-oQ3h-mtp)** *(3-bit, Splash 1.9.0)* | `34.8 s` | `119–134 tok/s` | **`20 GB`** | Saves `5 GB` of RAM at `120K` context, runs fast in Splash, and stays solid on planned coding and agent tasks | Leaks occasional Chinese characters in Russian; drops accuracy more often on complex financial SQL | **Pick on `24–32 GB` Macs** when 4-bit Stock is too tight (double-check non-English prose and finance SQL) |
| **[CreeJee Multilingual-Fix](https://huggingface.co/CreeJee/Swift-Qwen4-35B-A3B-UD-Multilingual-Fix-GGUF)** *(4-bit, Splash 1.9.0)* | **`20.6 s`** | `128 tok/s` | `25 GB` | Cleanest Russian prose of every build tested (zero CJK bleed or mixed words in our checks); fast in Splash | Still needs human proofreading; trails Stock on single-prompt coding and complex SQL, and inherits Swift's reasoning-cap failures | **Pick for Russian writing/explanations**; stick to Stock for complex coding |
| **[Swift](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF)** *(4-bit, llama.cpp / Splash)* | `88.6 s` *(llama)* | `110` *(Splash)* / `61` *(llama)* | `~24 GB` | Best performer on messy analytical SQL and strong when following an explicit plan | Deadlocks on single-prompt coding and struggles in terminal tasks on `high`. **`xhigh` follow-up**: fixes single-prompt proxy at `3.5×` the time/tokens (`5.7 min`; fails to compile on README `temp=1.0`) and still trails Stock in terminal tasks | **Pick** as a secondary model for complex SQL; use Stock for daily coding |
| **[AtomicChat v6 + LoRA](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF)** *(4-bit, llama.cpp)* | `108.8 s` | `48 tok/s` *(61 no LoRA)* | `~24 GB` | Uncensored branch; holds up decently on complex SQL | Repair LoRA cuts speed ~21% and hurts speculative decoding; trails Stock on hard coding and terminal tasks | **Pick only if uncensored output is required** (test without heavy LoRA first) |
| **[Fable-5 Distill](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF)** *(4-bit, llama.cpp only)* | `87.2 s` | `72 tok/s` | `~24 GB` | Very fast on small, localized code edits | Not supported in Splash; loops or silently fabricates results on harder debugging; heavy CJK bleed in Russian | **Skip** as a general replacement for Stock |
| **[TableFree](https://huggingface.co/gr0010/Qwen4-35B-A3B-TableFree-GGUF)** *(4-bit, 1 file, llama.cpp only)* | `76.3 s` | `73 tok/s` | `~24 GB` | Single GGUF without a separate PLE table; highest raw `tok/s` inside `llama.cpp` | Not supported in Splash; loops during reasoning and finishes real tasks slowest of all; leaks CJK in Russian | **Skip** if task completion matters more than raw `tok/s` |

*¹ `ISTA IQ3_XXS` (`14.5 GB`) was paired with the same cached `10.7 GB` PLE table used by the other builds for equal local memory conditions (`Splash` streams it from SSD). Quality tasks are single runs (`N=1`); full methodology, task definitions, and per-task scoreboards live in [`benchmarks/summary_tables.md`](benchmarks/summary_tables.md).*

> **Tested another build or your own hardware?** Tried `Unbound`, `Ora`, `oQ2.5h`, another reasoning setting, or your own Mac/GPU? **Feel free to open a PR or Issue in this repo** — verified runs will be added straight to the tables.

---

## Which Engine Fits Your Mac?

### Quick Pick by Mac Memory

| Mac Memory | Recommended Stack | Caveats |
|---|---|---|
| **`48 GB+`** | **`Splash 1.9.0`** (Stock 4-bit Qwen 4) or **`trymirai/uzu 0.7.13`** (`Mirai-M` 4-bit) | Comfortably holds `120K–160K` context (`21–25 GB`) alongside IDE, browser, and Docker |
| **`32 GB`** | **`Splash 1.9.0`** + **`oQ3h`** (`20 GB` through `120K`) or **`ISTA IQ3_XXS`** (`18 GB` through `160K`, coding agents only) | Leaves breathing room for regular desktop apps without swap |
| **`24 GB`** | **`Splash 1.9.0`** + **`ISTA IQ3_XXS`** (`18 GB`, coding agents) or **`oQ3h`** capped with `--max-memory 18G --max-context 70K` | Close heavy background apps; under `18G`, Splash streams part of routed experts from SSD |
| **`16 GB`** | Not enough memory for `Qwen4-35B-A3B` (needs `18–25 GB`) | Use smaller models (`7–10 GB`); the cache and memory hygiene rules here still apply |

### Engine Comparison (Stock 4-bit Qwen 4, `64K` Context, MacBook Pro M5 Pro `48 GB`)

| Engine | Prefill (`64K`) | Decode (`64K`) | Memory | When to Choose It |
|---|---:|---:|---:|---|
| **[`Splash 1.9.0`](run_recipes.txt)** *(GGUF + DFlash2)* | `30.5 s` | `116 tok/s` *(156 on Go)* | `25 GB` | **Best all-rounder on Mac**: open GGUF, native 3-bit (`oQ3h`, `ISTA`), solid prefix cache, `120K–160K` context |
| **[`trymirai/uzu 0.7.13`](run_recipes.txt)** *(Mirai-M)* | **`21.0 s`** | **`128–138 tok/s`** | `21–23 GB` | Fastest long-context prefill and raw speed; custom weights format (`Apache-2.0`); keep `max_tokens` headroom (see cache audit) |
| **[`oMLX 0.8.6rc2+`](run_recipes.txt)** *(MLX + DFlash2)* | `31.0 s` | `73 tok/s` | `26–27 GB` | Good MLX GUI/server option; noticeably slower than `Splash 1.9.0` at `120K` |
| **[`Strata Metal`](benchmarks/summary_tables.md)** | `52.5 s` | `75 tok/s` | `~23 GB` | Strong on CUDA/PC; trails `Splash` and `uzu` on Apple Silicon |
| **[`llama.cpp b13171`](run_recipes.txt)** *(GGUF + MTP-2)* | `84.7 s` | `66 tok/s` | `~25 GB` | Universal open standard, runs any GGUF build, main choice on Linux and Windows |
| **[`Ollama 0.40.21`](run_recipes.txt)** | `50.2 s` | `51 tok/s` | `30 GB` | Fastest 1-minute setup with `OLLAMA_CONTEXT_LENGTH=40000` (`64K` exceeds a `28 GB` budget) |

---

## Launch Commands & Repository Map

After starting any engine, verify three things on two back-to-back requests: **real memory** (`phys_footprint` in Activity Monitor, not just `ollama ps`), **prefix cache hit** (turn 2 should start in `~0.2–1.0 s`), and a **stable `tools` list** from turn 1 (adding `tools` on turn 2 wipes the cache across engines).

| What You Need | File |
|---|---|
| Verified launch commands (`Splash`, `uzu`, `oMLX`, `llama.cpp`, `Ollama`) | [`run_recipes.sh`](run_recipes.sh) · [`run_recipes.txt`](run_recipes.txt) |
| Local AI from scratch without bloat | [`LOCAL_AI_QUICKSTART.md`](LOCAL_AI_QUICKSTART.md) |
| Strict 2nd-pass Russian text repair prompt (preserves numbers & API fields) | [`text_repair_recipe.txt`](text_repair_recipe.txt) |
| Full test methodology, raw scoreboards (`2026-12-08 → 12-22`), `uzu` cache audit & errata | [`benchmarks/summary_tables.md`](benchmarks/summary_tables.md) |
| **Community benchmarks** (`25+` reader setups across Mac & GPU, incl. `1M` context) | [`benchmarks/COMMUNITY.md`](benchmarks/COMMUNITY.md) |
| Full version history (`v1.0 → v1.14`) | [`CHANGELOG.md`](CHANGELOG.md) |

---

**YouTube:** [Vitaly Yushkevich | Modern SWE & AI](https://www.youtube.com/@yushkevichv_swe) · **License:** [MIT](LICENSE)
