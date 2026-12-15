# Reproducing the M6 workloads / Воспроизведение

**No model is required to audit the published measurements.** From the extracted directory, use Python 3.10+ and the standard library only. Run without `-O`. Keep all new files outside the package, including the outer ZIP.

```sh
python3 -IB scripts/verify.py
```

This validates SHA-256, CSV relationships, per-case accounting, probe medians, cache continuity, selected limits, bin totals, and the packaged figure. It does not exercise an engine. To reproduce the input generator or run new measurements, read the rest first.

**По-русски.** Для проверки опубликованных данных достаточно команды выше. Она не запускает модель. Остальные команды — инструкция для самостоятельного нового эксперимента на отдельном стенде, а не обязательная часть проверки. Названия каталогов условны. Не запускайте одновременно две модели. Для короткого сравнения достаточно MD1 и SN на разных запусках. Для длинных запросов сначала проверьте свободное место, резерв памяти, температуру и политику записи SSD. Клиент не отключает защиты, но и не заменяет внешний мониторинг. Не используйте системный диск в качестве автоматического запасного хранилища. Не смешивайте артефакты новой серии с историческими результатами.

### Language review without inference

`verify.py` includes the language table checks. To check those joins, example classifications and counts alone: `python3 -IB scripts/check_language.py`. For holders of the original synthetic response texts, optionally pass a private UTF-8 JSONL file outside the release folder with one object per saved streaming answer (`session`, `case`, `content`). The optional scan compares script counts for all 160 and checks the quoted synthetic fragments. It does not detect every language error automatically. It is **not** a command to regenerate text. English-switch annotations require contextual review. No protected input data or full response collection is required for the default checks. The secondary set is intentionally not reproducible from source text in a public package.

Для сверки таблиц без запуска модели: `python3 -IB scripts/check_language.py`. Необязательный локальный анализ JSONL предназначен только для уже сохранённых ответов. Для содержательной оценки нужна ручная проверка. Никакой из этих скриптов не отправляет проверяемый текст наружу.

## 1. What is and is not reproduced

- The synthetic Russian wording, vocabulary extraction, generation caps, seeds, tool definition, message ordering, fake tool result, and adaptive lengths are in [workloads.py](scripts/workloads.py). The functions for streaming, the initial prompt, marker corpus and growing blocks derive directly from the measured programs. `run_cases()` mirrors the completed branch sequence, not an open-ended stress test. No user data is needed.
- Offline reconstruction using the archived assistant replies and original tokenizer matched 158/158 reconstructible streaming `messages` **and** `tools` hashes and their output caps. The two `a128-6` requests have stored hashes and measured figures, but their original tool call IDs were not retained as reusable history, so they were not independently reconstructed. The four nonstreaming tool calls have separate success, token and elapsed-time records; no invented TTFT or message hash. The published material omits raw generated text, tool IDs, raw logs, private paths and system-specific supervisor code.
- This is an **adapted** standalone client, not the original host supervisor. Its scenario assembly was checked offline; no fresh inference or live validation of the portable transport was performed to prepare this archive. New outputs and call IDs can change later prompt hashes, token counts and timings. The archived 160 streaming + 4 forced tool calls exclude setup smoke checks. Cache prehistory, file cache, USB/Thunderbolt topology, launch state and policy stops cannot be reproduced from the seed alone.

## 2. Hardware, downloads and layout

Use a separate test Mac and a new folder on a verified external APFS NVMe volume. The recorded Mac ran macOS 27.2.1 (26B131), Apple M6, 32 GiB unified memory, 12 GPU cores reported by Splash. `iogpu.wired_limit_mb` was observed at 29696; this is **not** a command to change it. Swap stayed managed by macOS. Do not change OS protections to force completion.

[artifacts.csv](data/artifacts.csv) lists 12 exact public download URLs, file sizes, relative destinations and SHA-256 from the acquisition manifests and verified acquisition receipts. Use the pinned revisions, not `main`. They identify the files used, not a guarantee of continuing availability. Retrieve only from verified upstreams, review the engine and model licenses, and check available space for archives, extracted engines, weights, caches, temporary files and output. No weights or binaries are redistributed. These scripts do not require an account.

```text
ROOT/                           new, private, external workspace
  downloads/                    pinned archives
  bin/mirai-aarch64-apple-darwin
  splash-1.8.1-arm64-macos26/    extracted distribution, including python/ and install/
  models/mirai-m/               config.json, tokenizer.json, model.safetensors, encoding.json
    speculator/                 config.json, model.safetensors, shapes.json
  models/mirai-ar/              same four main files; no speculator/ directory
  models/UD-IQ4_XS/             both numbered GGUF shards in one directory
  models/inco-draft/            config.json and model.safetensors
  home/ data/ cache/hf/ tmp/ kv-nvfp4/ kv-int8/ results/
```

1. Set `ROOT` to a private **absolute** directory outside this release. Create directories in the layout. Place assets at the relative paths in the CSV. Even the Splash benchmark client uses the Mirai tokenizer JSON to generate the same synthetic *words*; Splash inference still uses its own tokenizer. Splash-only replay needs the Splash files plus this small tokenizer, not the Mirai weights.
2. Optional offline check **before** timing: `python3 -IB scripts/check_assets.py "$ROOT" both` (or `mirai`, `splash`). This reads all selected bytes and can warm the file cache. Allow the host to settle. Verify archive contents before extraction. Place the Mirai executable under `bin/`, extract the complete Splash directory into `ROOT`, preserving its layout and executable permissions.
3. For Mirai add the supplied [encoding.json](config/encoding.json) to the model directory. For AR make a separate APFS copy/clone of the four non-speculator files as shown; do not delete anything from the original. DFlash uses the complete original package with `speculator/`. Neither branch was created by editing the model internals. There is no assumed `--no-dflash` switch. For Splash, point to the first GGUF, keep the second alongside it, and use the specified Inco DFlash2 directory; no vision projector.
4. The measured NVFP4 series reused a persistent cache directory across process restarts. For the closest sequence use SN → SI (separate INT8 cache) → SL → SG. Do not delete the SN cache before SL. A fresh SG alone is a valid new comparison, not a recovery of the same on-disk state. Exact cache hits are observations; do not force the output counters.

## 3. Launch templates — operator action only

The literal templates in [profiles.json](config/profiles.json) use neutral `${ROOT}`, `${PORT}` and `${LOOPBACK}` placeholders. `show` **prints** a shell-quoted command and does not launch a server. It checks that `localhost` resolves to loopback. Set your own unused port and paths. Inspect each printed command, then launch it separately under local monitoring. Use profiles MD, MA, SN, SI, SL or SG, not session IDs such as MD1. If a binary or loader is unavailable, report incompatibility rather than quietly changing versions.

```sh
# ROOT, PORT are supplied by the operator; no network endpoint is embedded.
: "${ROOT:?set ROOT}" "${PORT:?set PORT}"
python3 -IB scripts/replay.py show MD "$ROOT" "$PORT"
python3 -IB scripts/replay.py show SN "$ROOT" "$PORT"
```

One engine at a time. Wait until weights are ready, check the intended model ID via `GET /v1/models` and verify effective context, KV, draft, text-only status and storage paths (Splash `GET /status`). These are server-side profiles, not a replacement for the hardware check. Use interactive starts, record the server log, and ensure the machine is idle with normal pressure and no competing clients. Stop if the volume changes, paths move, the server loses readiness, swap activity grows rapidly, headroom is lost, the SSD budget gates writes, or thermal/pressure limits are reached. Do not automatically retry a stopped run. Shutdown by the engine’s normal method before changing profiles. `--monitored` is an operator acknowledgement, **not** a watchdog. The original setup included separate external admission and abort controls, which are not portable. A long context can produce hundreds of GiB of reads even with zero swap.

## 4. Reference client — separate opt-in inference

The `run` action makes real local requests. It never downloads files, changes kernel settings, starts/stops processes or invokes a real function. It uses direct loopback HTTP, not environment proxies. A fresh output directory is required; interrupted attempts are not auto-resumed. For each row below start the matching server first. Example **only for the MD profile**:

```sh
T="$ROOT/models/mirai-m/tokenizer.json"
python3 -IB scripts/replay.py run MD1 "$T" "$PORT" "$ROOT/results/MD1" --monitored
```

| Session | Profile | Sequence after startup checks |
|---|---|---|
| MD1 | MD | Boundary test, 32/64/128K. Do not reproduce the historical guard stop. |
| MD2 | MD | Separate process; 192/256K. |
| MA | MA | Boundary, 32/64/128/192/256K, four short extensions. |
| MQ | MD | Five questions each at 64/128/192K; historical 256K subset stops after three. |
| MQ224 | MD | 224K, five questions. |
| MAQ | MA | 256K QA plus nine small updates. |
| SN | SN | Boundary, 64/128K. Saves `sn-prefix.json` for restore. |
| SI | SI | Boundary, 64/128K, then 128K tool task. |
| SL512 | SL | Restore from SN, 128/256/512K tasks; stops before extensions. |
| SL | SL | Same start as SL512; then 640/768/1024K extended history, no last `q1024-gen`. |
| SG | SG | Small seed followed by 28 cumulative turns with 12 probes. |

The terminated 272K AR attempt (MA272) is **not** a replay target. Do not run both SL512 and SL as if continuing one session. They are alternatives. In a separate shell with the proper single server active, for example:

```sh
# After SN has completed and its server has stopped. Start the SL profile separately.
python3 -IB scripts/replay.py run SL512 "$T" "$PORT" "$ROOT/results/SL512"   --sn-prefix "$ROOT/results/SN/sn-prefix.json" --monitored --long
# Alternative independent growth experiment with SG server and SG budget:
python3 -IB scripts/replay.py run SG "$T" "$PORT" "$ROOT/results/SG" --monitored --long
```

The tool test forces `read_sensor` with `sensor=T7` and returns a fixed simulated 17 °C. Never execute tool names supplied by a model. The client validates the forced call and appends the fixture. Both API modes use `temperature=0`, seed `8317`, stream with usage except tool call, and no reasoning (`disabled` on Mirai; `none` on Splash). The seed does not guarantee identical generations. A change to the tool description is intentional in `tools-changed`. Do not inject extra system messages, tool definitions or chat templates.

## 5. Measurement contract

- Use a monotonic client clock. TTFT is the first nonempty streamed content, reasoning or tool delta, not HTTP connection time and not the end of the response. The stream must provide a finish reason, usage and the completion sentinel. Record latency from POST until stream end separately from server startup. Nonstreaming call time is end-to-end; TTFT is blank. `wall_s` includes client instrumentation. Do not add it to request times.
- Report incoming prompt, cached, input minus cached, generated and finish reason. `messages_sha256` hashes UTF-8 `json.dumps(messages, ensure_ascii=False)`; tool digest uses `json.dumps(tools, sort_keys=True)` with defaults. Compare the initial user workload and tool hashes. Hash equality does not assert identical engine serialization of a chat template. For each new run preserve the local records; never upload unscreened log files.
- Mirai PP and decode: read `prefill`/`decode` rates in the per-request engine log (one client). Splash: use `timings.prompt_per_second` and `predicted_per_second`. Do not confuse with client estimates. For `client_decode_tps`, use `(output−1)/(last_visible−first_visible)` where defined. The original client also waited about 0.42 s for counters after streamed calls. The portable client does not duplicate every monitoring delay.
- For growth, sample `GET /metrics` immediately before and after each request. Use deltas of `splash_disk_spilled_kv_read_bytes_total` for active reads, `splash_disk_read_bytes_total`, `splash_disk_written_bytes_total` for cache traffic; `splash_disk_write_budget_bytes` is a remaining allowance, not free SSD space. Detect counter resets and `splash_disk_writes_gated` before interpreting deltas. Never add logical KV and physical disk totals.
- Independently sample process `phys_footprint` for the inference process (Mirai) or the engine process group (Splash), system pressure, compressor, swap-in/out and thermal state. Track monotonic physical read/write bytes per internal and external **whole device**; resolve the APFS physical store, not an assumed disk number. Baseline before and after the window, include sample counts, and identify any unrelated traffic. The supplied client records stream data, not platform-specific I/O or automatic system supervision. Match the measurement **definition**, not a hard-coded device or an invented host counter.
- Cold here means a first request on a loaded service, not uncached model files or fresh OS boot. Retain all refusals, terminations and wrong markers. Compare multiple independent runs before drawing latency percentiles. Existing measurements do not supply those repeats.
