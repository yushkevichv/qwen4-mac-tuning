# Local AI From Scratch Without Bloat

> 🌐 **English** | **[Русский](LOCAL_AI_QUICKSTART.ru.md)** | 📖 **[Full Benchmarks & Engine Audits](README.md)**

An evergreen practical guide: where running models locally already pays off, exact hardware thresholds, the three clean layers of a local stack, and a two-request sanity check. Specific models like `Qwen4-35B-A3B` and `Qwen3.8-Flash-Next` appear strictly as **current examples as of December 2026** — the setup pattern stays the same as newer weights ship.

---

## 1. Honest Boundaries: When Local Wins vs. When Cloud Is Easier

Local inference is not a drop-in replacement for frontier cloud models in every task. Pick based on workload:

| Workload | Local | Cloud | Why |
|---|---|---|---|
| NDA codebases, internal data, production logs | **Yes** | Restricted | Everything stays on `127.0.0.1`. |
| Offline work, flights, unreliable networks | **Yes** | No | Once weights are cached, zero internet needed. |
| High-volume edits, unit tests, refactoring, SQL within `32K–64K` | **Yes** | Pricier | Zero marginal token cost across dozens of agent turns. |
| Greenfield system architecture, `>128K` monorepos, obscure debugging | Secondary | **Better** | Frontier cloud models hold much deeper long-horizon reasoning. |
| Laptop with `≤16 GB` RAM and no discrete GPU | Tiny helpers only | **Better** | Agent-capable models will either spill into swap or fail to load. |

**Rule of thumb:** if the model + KV cache leaves room for your IDE and containers, and cold prefill stays within `15–40 s`, a local coding agent pays off daily.

---

## 2. Hardware Thresholds (Strictly Backed by Measurements)

Numbers below come from our controlled `M5 Pro 48 GiB` benches (`2026-12-08 / 12-10 / 12-11`), `boolkin`'s reproducible `RTX 3070 8 GB` report, and verified community runs. Examples reference a `35B MoE` coder (`Qwen4-35B-A3B`, `1M` native context).

| Hardware Tier | What to Run (Dec 2026 example) | Measured Speed & Memory | Honest Verdict |
|---|---|---|---|
| **`≤16 GB` RAM** (Mac or GPU-less PC) | Small `4B–9B` models or cloud API | `35B`-class engines need `16–25 GiB` even compressed | Stick to cloud for real coding agents. |
| **`24 GB` Mac (Apple Silicon)** | **`Splash 1.8.0`** (`--max-memory 18G`) + `UD-Q2_K_XL` or `UD-IQ3_XXS` | **`16.0–17.0 GiB`** `phys_footprint` up to `64K`, **`119.5–130.0 tok/s`**, **`3/3` Go+Laravel**, **`6/7` Dirty SQL** (`LookAtMyQuant-14.7GB` passes `7/7` SQL, but climbs to `19–25 GiB` fp with `242.9–519.4 s` cold prefill) | **Workable coding agent with caveats:** close heavy Docker/IDEs and accept a minor drop on complex multi-step analytics. |
| **`8–12 GB` VRAM + `32 GB` RAM** (NVIDIA / AMD) | `Strata` / `RustingStrata` / `llama.cpp` + `UD-IQ4_XS` or `UD-Q4_K_XL` (CPU/RAM offload) | `RTX 3070 8 GB` (`boolkin`, `Strata 0.2.28` + `UD-IQ4_XS`, `64K` `int8`): **`102.1 t/s`**, **`18/18` PASS** (whereas tight `Compact` dropped to **`5/14`** with `4–5×` wasted reasoning). `RTX 3060 12 GB`: **`41 tok/s`** up to `240K`. | **Strong daily workstation setup:** do not over-compress to 2-bit just to fit VRAM; pick an engine that saturates all CPU cores cleanly. |
| **`48+ GB` Mac & `24+ GB` VRAM** | Mac: `Splash 1.8.0`, `uzu 0.7.13`, or `oMLX 0.8.6rc1` (`Q4`, `28 GiB` budget). PC: `Strata`, `vLLM`, `llama.cpp` | `48 GiB` Mac: **`113–128 tok/s`**, `21–27 GiB` fp, `3/3` Go+Laravel in `66–82 s`, `120K` swap-free. GPUs: `RTX 5070 Ti 16 GB` → `160–180 tok/s` (`512K`); `RX 7900 XTX 24 GB` → `107–115 tok/s`; `2× RTX 3090` → `160 tok/s`. Pushing `180B Q2_0` onto a `48 GB` Mac (`kapitsa`) runs at `28.6–30.2 tok/s`, passes `3/3` code (`9–11×` slower), and reads `15.97 TB` from SSD. | **Full daily driver** up to `120K`. `180B` models on `48 GB` are enthusiast experiments, not replacements for `35B Q4`. |

---

## 3. Three Clean Layers Without Bloat

Every local setup consists of exactly three independent layers:

```text
[ 1. Model Weights ]  ──▶  [ 2. Inference Engine ]  ──▶  [ 3. Client / Agent ]
     GGUF / MLX            http://127.0.0.1:<port>/v1      Any OpenAI-compatible UI
```

### Layer 1: Weights Sized to Your Memory

Never size weights from file size alone — leave headroom for KV cache and compute buffers:
- **`24 GB` Mac:** **`UD-IQ3_XXS`** or **`UD-Q2_K_XL`** with an `18G` engine cap (`16–17 GiB` real footprint).
- **`48+ GB` Mac or `12+ GB` VRAM + `32 GB` RAM:** **`Q4` / `UD-Q4_K_M` / `UD-IQ4_XS`** for full reasoning accuracy.

### Layer 2: Engine ("2-Click GUI" vs. Fast CLI Server)

On `M5 Pro 48 GiB`, we measured the exact speed cost of GUI convenience in **`LM Studio`** (`llama.cpp@2.86.1`, `UD-Q4_K_M`):
- **`LM Studio` (`mmap+mlock`, `f16` KV):** `51.2–52.2 tok/s`, **`3/3` Go+Laravel in `151.5 s`**, holding `24.3–25.1 GiB RSS` + `5.6–11.0 GiB` `phys_footprint`. That is **`1.84×` slower** than `Splash 1.8.0` (`82.3 s`) and **`2.30×` slower** than `uzu 0.7.13` (`65.8 s`), while `LM Studio`'s MLX backend refused `oQ4e-mtp` under default guardrails.
- `Unsloth Studio` provides a clean FastAPI Web UI (`:8888`), wrapping `llama-server` underneath.

So keep the rule simple: **use GUI tools (`LM Studio`, `Unsloth Studio`, `Ollama`) to test an idea in two minutes; switch to a fast CLI server (`Splash` / `uzu` / `Strata` / `llama-server`) for daily coding.** Run strictly **one** engine in memory at a time.

#### Option A: macOS (`Apple Silicon`)

```bash
# Option A1 (Best all-rounder for 24 GB & 48+ GB Macs — open GGUF, flat memory)
# On 24 GB Mac: use :UD-Q2_K_XL (or :UD-IQ3_XXS), --max-memory 18G, --max-context 70K.
# On 48+ GB Mac: use :UD-Q4_K_M, --max-memory 28G, --max-context 160K.
splash serve \
  --model unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M \
  --language-only \
  --host 127.0.0.1 --port 18437 \
  --max-memory 28G --max-context 160K --max-cache-disk 8G \
  --max-concurrent-requests 1 --kv-format int8 --state-format fp32 --no-webui

# Option A2 (Fastest raw throughput on 48+ GB Macs, Apache-2.0 weight package)
mirai-aarch64-apple-darwin server \
  --model <path/to/uzu-0.21.0-weights> \
  --host 127.0.0.1 --port 18437 --prefix-cache

# Option A3 (1-minute quick trial with safe context cap)
OLLAMA_FLASH_ATTENTION=1 OLLAMA_CONTEXT_LENGTH=40000 ollama serve
```

#### Option B: Windows / Linux (`NVIDIA` or `AMD GPU + 32 GB RAM`)

```bash
# Option B1 (NVIDIA RTX 8–16+ GB VRAM: fast hybrid execution via Strata / llama.cpp)
# Tip for 8 GB VRAM: prefer UD-IQ4_XS / UD-Q4_K_XL with int8/q8_0 KV + RAM offload
# rather than squeezing into ultra-low 2-bit quants that bloat reasoning tokens.
llama-server \
  -m <path/to/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf> \
  --host 127.0.0.1 --port 18437 \
  -c 65536 -np 1 -ngl 99 --flash-attn on \
  -ctk q8_0 -ctv q8_0 --no-webui --spec-type draft-mtp --spec-draft-n-max 2

# Option B2 ("2-click" GUI on Windows/Linux)
# Open LM Studio or Unsloth Studio (:8888), load UD-Q4_K_M / UD-IQ4_XS,
# enable Flash Attention + Q8_0 KV cache, and serve on 127.0.0.1:18437.
```

### Layer 3: Client (`localhost:.../v1`)

Point any coding harness (`pi`, `OpenCode`, `Cline`, `Continue`, `Cursor` custom endpoint, or Python `openai` SDK) to:
- **Base URL:** `http://127.0.0.1:18437/v1` (or your GUI server port)
- **API Key:** any non-empty placeholder, e.g. `local`
- **Model ID:** the string returned by `GET /v1/models`

**Critical client invariant:** keep your system prompt and `tools` array ordering identical across turns, otherwise prefix caching breaks on every step.

---

## 4. Two-Request Verification Checklist

Before loading a full project, run two consecutive turns on the same prompt and `tools` schema:

1. **Request 1 — Check real OS memory (never rely only on `ollama ps`):**
   - **macOS:**
     ```bash
     top -l 1 -pid $(pgrep -n -f "splash|mirai|llama-server|omlx|ollama") -stats pid,command,mem,rsize
     ```
     Check **`MEM` (`phys_footprint`)** or *Activity Monitor → Memory*: stay **`≤17–18 GiB`** on a `24 GB` Mac and **`≤28 GiB`** on a `48 GB` Mac (`ollama ps` under-reports runner buffers).
   - **Linux / Windows (`NVIDIA`):** run `nvidia-smi` + Task Manager / `free -h` to verify VRAM isn't spilling invisibly into slow shared PCIe memory.
2. **Request 2 — Verify warm prefix cache:**
   - Send a short follow-up turn in the same conversation.
   - First visible token should arrive in **`0.2–1.0 s`**. If you wait `15–60 s` again, check if your client reordered `tools`, altered the template, or (on `uzu`) hit a `max_tokens` truncation.
