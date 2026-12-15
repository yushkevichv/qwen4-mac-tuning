# Qwen4-35B-A3B on a 32 GiB Mac mini M6

[Language stability and output artifacts](#9-language-stability-and-output-artifacts)

**Mirai 0.7.14 vs Splash 1.8.1 · First input, prefix reuse and long-context cost · 15 December 2026**  
[Русский](REPORT.ru.md) · [Reproduction](REPRODUCE.md) · [Request data](data/requests.csv) · [Data dictionary](DATA.md)

**Which engine would I use?** For a new large prompt that fits, Mirai-M was faster to first token[11]. At 128K, DFlash needed 57.36 s vs 96.28 s for Splash NVFP4 on the same initial message, with similar decode speed (64.2 vs 59.1 tok/s)[11]. For a growing text-only session I would start with Splash, target **256–512K**, and keep 768K available when preserving context matters more than latency and SSD traffic[13][14]. That is a planning choice, not a model limit or a universal optimum.

**The million-token observation was not a cold million-token prefill.** It also was not the 26G session[12]. Four measurements answer different questions[12][13][14]:

| Question | Observation | What it does not show |
|---|---|---|
| What is the configured window? | 1,048,576 tokens including output, Splash SL and SG | Usable capacity at any latency |
| What is the largest verified request? | SL, 25G: 1,048,127 input + 23 output = **1,048,150**. Already cached: 786,208 | Cold 1M ingestion, long generation at that depth |
| How far did one growing history go? | SG, 26G: **1,037,801** after 28 additions, 27/28 marker checks | Many hours of interactive use or 100% recall |
| How far did the full seven-step task pass? | SL, **512K**, 7/7 including one forced synthetic tool call and use of its result | Failure above 512K: the same task was not attempted there |

![Initial 128K latency and active spill reads on the 16K probes](figures/context-cost.svg)

## 1. Scope and setup

This is supporting material for [qwen4-mac-tuning](https://github.com/yushkevichv/qwen4-mac-tuning)[1]. The community entry in the publication-time README is a summary of this evidence, not an independent replication[2]. The project snapshot available at measurement time was `00eb8619…`[3]. These are not the repository’s M5 Pro workloads, repetitions or hardware. Do not pool their rates with these rows.

The host was an Apple M6 Mac mini, 32 GiB unified memory, macOS 27.2.1 (26B131), with 12 GPU cores reported by Splash and an external 2 TB NVMe in an OWC Express 1M2 40G enclosure[20]. The external APFS volume stored weights, the streamed embedding table and persistent KV[20]. The observed Metal wired limit was 29,696 MiB, not a recommendation to change it[20]. One loaded test engine and one client at a time. Swap remained under macOS control.

| Session IDs | Tested package | Operational distinction |
|---|---|---|
| MD1, MD2, MQ, MQ224 | Mirai-M, bundled DFlash | Prefix cache on; no deliberate compute-weight or KV offload. PLE file-backed. |
| MA, MAQ, MA272 | Same Mirai target, autoregressive | Separate copy without `speculator/`; no destructive changes to weights |
| SN | Splash NVFP4 | 25G memory, 512K context flag, 9G cache, 32G daily write setting |
| SI | Splash INT8 | 25G memory, 256K context flag, 6G cache, 32G daily write setting |
| SL | Splash NVFP4 | 25G, 1,048,576 context, 12G cache, 64G daily write setting |
| SG | Splash NVFP4 | 26G, 1,048,576 context, 14G cache, 96G daily write setting |

Mirai used the 0.7.14 ARM64 server and `trymirai/Qwen4-35B-A3B-M` revision `4d3b9b02…`, the Mirai-M 4-bit distribution[4][6][18]. Mirai KV was left at the runtime default; its dtype was not independently verified[20]. The AR control used the same main assets, codec and tokenizer, omitting the bundled draft[19]. Splash 1.8.1 used `unsloth/Qwen4-35B-A3B-GGUF` UD-IQ4_XS `3260a77d…` and `incoai/Qwen4-35B-A3B-DFlash2` `c5a91526…`[5][7][8]. This compares **deployable stacks**, not two identical weight tensors, draft implementations or KV formats.

Full file sizes, revisions, checksums and redacted command arrays are in [artifacts.csv](data/artifacts.csv) and [profiles.json](config/profiles.json)[18][19]. Temperature 0, seed 8317, reasoning disabled (`disabled` vs `none`), streaming with usage except the forced tool step[19]. Server startup and weight loading are outside request TTFT[19][21]. K = 1,024 tokens; GiB = 2³⁰ bytes. Labels are targets; the CSV gives actual token counts. All point estimates below are individual observations, not p95 or replicate averages[11][12].

## 2. Same initial messages: first input versus follow-ups

A fixed Russian instruction places a marker before deterministic filler and asks for a long list[21]. The first reply was capped at 160 tokens and ended by `length`[21]. The next user message asks for the marker (cap 36); after its natural `stop`, the last one asks only for `Проверено` (cap 32)[21]. At 64K and 128K the initial message and tool hashes match across all four stacks; at 32K, 192K and 256K the matched comparison is Mirai-only[11][12]. Later histories depend on actual replies. A hash match is not proof of identical chat-template serialization.

PP and Gen are engine prefill and decode in tokens/s for the initial reply. TTFT and the two follow-up columns are client seconds. “Word” is the last substring check, not a quality score for the long answer[21]. All initial and follow-up marker checks in this table passed[11].

| K | ID | Prompt | Cached | PP | Gen | TTFT | After length | After stop | Peak GiB¹ | Word |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | MA | 32376 | 0 | 2441.4 | 47.4 | 13.298 | 0.130 | 0.137 | 21.13 | PASS |
| 32 | MD1 | 32376 | 0 | 2429.6 | 62.4 | 13.393 | 13.482 | 0.326 | 21.57 | PASS |
| 64 | MA | 65144 | 0 | 2374.4 | 47.2 | 27.541 | 0.160 | 0.160 | 21.67 | PASS |
| 64 | MD1 | 65144 | 0 | 2362.8 | 58.9 | 27.797 | 0.342 | 0.168 | 21.98 | PASS |
| 64 | SI | 65144 | 160 | 1391.9 | 71.3 | 46.759 | 0.113 | 0.112 | 22.54 | PASS |
| 64 | SN | 65144 | 160 | 1432.3 | 62.9 | 45.454 | 0.112 | 0.111 | 22.32 | PASS |
| 128 | MA | 130681 | 0 | 2296.3 | 46.2 | 57.077 | 57.832 | 0.236 | 22.91 | PASS |
| 128 | MD1 | 130681 | 0 | 2289.5 | 64.2 | 57.363 | 0.232 | 0.224 | 22.76 | PASS |
| 128 | SI | 130681 | 160 | 1317.8 | 60.8 | 99.181 | 0.122 | 0.120 | 24.02 | PASS |
| 128 | SN | 130681 | 160 | 1357.5 | 59.1 | 96.278 | 0.268 | 0.120 | 23.02 | FAIL |
| 192 | MA | 196217 | 0 | 2252.7 | 46.2 | 87.442 | 0.292 | 0.288 | 23.77 | PASS |
| 192 | MD2 | 196217 | 0 | 2244.6 | 59.8 | 87.733 | 0.299 | 0.309 | 23.98 | PASS |
| 256 | MA | 261753 | 0 | 2213.7 | 45.9 | 118.661 | 0.356 | 0.346 | 24.83 | PASS |
| 256 | MD2 | 261753 | 0 | 2192.9 | 57.0 | 119.827 | 0.368 | 0.382 | 25.05 | PASS |

¹ Mirai: recorded cumulative process high-water mark through that stage. Splash: peak sampled group footprint in the stage window. Different scopes: do not subtract the two columns to claim exact RAM savings. Per-request sampled peaks can be blank for very short calls[11][12].

- With zero cached tokens on Mirai vs 160 on Splash, these are cold vs **near-cold** prompt paths, not cold starts of macOS[11][12]. At 128K the same 130,681 input tokens took 57.36 s on MD1 vs 96.28 on SN; PP was 2,289.5 vs 1,357.5 tok/s[11]. At 64K SI actually had the highest initial decode rate, 71.3 tok/s, while still taking 46.76 s to first token. Prefill and generation answer different questions[11].
- At 256K Mirai DFlash reached 57.0 vs AR 45.9 tok/s (+24.18%) with similar PP, 2,192.9 vs 2,213.7 tok/s[11]. In the five-question task, MD completed all steps through 224K[13]. AR completed 256K and later reached 265,739. A conservative Mirai DFlash working range for these tests is **128–192K**, not its hard limit[12][13].
- SN at 128K recalled the identifier but refused the one-word check. The separate SL task at the same nominal depth succeeded. These cases test different behaviors; neither proves a general quality advantage of one KV format[11][13][20].

## 3. Cache behavior is conditional

In the independent boundary scenario `cut64` means a **64-output-token cap**, not a 64K context[21]. A stable tool schema and a session code were followed by a deliberately truncated response, a code check, a second code check and a one-line change to the tool description[21]. Cached **input tokens** from the following requests[12]:

| Sessions | After `length` | After `stop` | After description change |
|---|---:|---:|---:|
| MD1, MA | 0 | 7,548 | 0 |
| SN, SI | 7,520 | 7,520 | 0 |

This was not a universal Mirai cache miss[11]. MD1 at 32K and MA at 128K recomputed the prompt after `length`; most other large-prompt cases reused it[11]. Cache counts, not finish reasons or file names alone, should determine the classification. Across a Splash process restart with the same persistent cache, `SL/restore128` served **130,848 of 130,902** prompt tokens from a disk state, 54 new, correct marker, TTFT 0.603 s[12]. This was not an OS reboot, startup time or fresh 128K prefill.

## 4. Exact retrieval, revision and tools

Three codes appear near the start, middle and end[21]. The first five steps request B, A, C, C|A, then A and a revised B[21]. Whitespace is removed for exact matching[21]. Splash adds a forced `read_sensor(T7)` and then must combine the updated B, C and simulated reading 17[21]. No real function is executed[21]. Tool selection was forced, not freely planned[21].

| ID | Case | Correct / planned | First input | Cached | TTFT | Task, s | Max total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MAQ | qa256 | 5/5 | 261906 | 0 | 118.808 | — | 262064 |
| MQ | qa64 | 5/5 | 65298 | 0 | 27.645 | — | 65456 |
| MQ | qa128 | 5/5 | 130834 | 0 | 57.360 | — | 130992 |
| MQ | qa192 | 5/5 | 196370 | 0 | 88.081 | — | 196529 |
| MQ224 | qa224 | 5/5 | 229138 | 0 | 103.580 | — | 229296 |
| MQ | qa256 | 3/5 * | 261906 | 0 | 119.130 | — | 261969 |
| SI | a128 | 7/7 | 130834 | 160 | 99.535 | 103.75 | 131135 |
| SL | a128 | 7/7 | 130834 | 160 | 96.527 | 100.70 | 131135 |
| SL | a256 | 7/7 | 261906 | 160 | 206.804 | 211.13 | 262207 |
| SL | a512 | 7/7 | 524050 | 160 | 459.345 | 463.92 | 524351 |

`*` MQ at 256K: all three attempted answers were correct[13]. A memory-admission check deferred the other two, not two wrong answers[13]. A dash means a comparable full-task wall time was not recorded[13]. At 128K the SI and SL phase peaks were 25.05 and 23.27 GiB; cache history and profile settings differ. At 512K the first prompt took 459.345 s, but the five short streaming continuations took approximately 0.13–0.19 s to first token[12][13]. The 463.92 s task wall time includes instrumentation[13]. A subsequent 160-token generation is **not** part of the seven steps[13].

## 5. The capacity ladder: a cached extension, not a new book

Starting from the 512K task and its subsequent generation, SL appended blocks and checked an early code, the updated code and a new code. These rows are the short recall calls, not the following decode probes[12][21].

| K | Input | Cached | New | Output | Total | TTFT | PP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 640 | 654911 | 524544 | 130367 | 23 | 654934 | 149.857 | 870.9 |
| 768 | 785983 | 655136 | 130847 | 23 | 786006 | 160.161 | 817.8 |
| 1024 | 1048127 | 786208 | 261919 | 23 | 1048150 | 361.716 | 724.6 |

At the last point the engine processed **261,919 uncached tokens** at about 724.6 tok/s[12]. The answer `СЕВЕР-674|МОСТ-314|ЛЕС-7915` matched exactly, `finish=stop`[12]. Stored response and server completion log agreed despite a monitoring connection interruption. No follow-up 1,024K generation was credited[12][20]. `q1024-cold` is an unfortunate historical case name. The 216.7 tok/s `q768-gen` answer had a repetitive opening and is retained as an atypical observation, not a representative rate[12][20].

## 6. One continuous history: what does the next turn cost?

SG started with a 225-token input, 160 already cached, and a 7-token answer. A fixed tool schema remained present. Four accelerated fills per zone brought the history close to 256, 512, 768 and 992K; three successive probes added roughly 1, 4 and 16K, each with 160 output tokens[12][14][21]. Each zone starts at a different actual length and the three probes are not forks of one prefix[14]. 992K leaves space for the additions. This is **not** thousands of tiny agent interactions.

Input is total prompt length. New is input minus cached. Gap = previous total minus cached. KV is the logical active-spill read delta; device columns are physical traffic for the entire external drive during each request window, not additional KV[14]. PP and Gen are tok/s; TTFT is in seconds.

| Zone | +K | Input | New | TTFT | PP | Gen | KV read GiB | Device read GiB | Device write MiB | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 256 | 1 | 263172 | 1028 | 1.059 | 998 | 59.5 | 0.00 | 0.09 | 64.8 | 6 |
| 256 | 4 | 267429 | 4101 | 3.749 | 1104 | 63.1 | 0.00 | 0.27 | 76.8 | 4 |
| 256 | 16 | 283973 | 16389 | 14.198 | 1159 | 61.8 | 0.00 | 1.02 | 199.3 | 5 |
| 512 | 1 | 525319 | 1063 | 1.319 | 843 | 67.6 | 0.00 | 0.08 | 1.5 | 39 |
| 512 | 4 | 529579 | 4107 | 4.522 | 915 | 62.9 | 0.00 | 0.27 | 23.4 | 7 |
| 512 | 16 | 546124 | 16396 | 17.350 | 948 | 66.7 | 0.00 | 1.02 | 0.0 | 11 |
| 768 | 1 | 787463 | 1063 | 1.640 | 671 | 63.6 | 1.97 | 2.21 | 12.7 | 39 |
| 768 | 4 | 791720 | 4104 | 5.607 | 743 | 62.4 | 1.97 | 2.37 | 65.5 | 7 |
| 768 | 16 | 808264 | 16392 | 21.182 | 777 | 53.2 | 6.50 | 7.91 | 198.7 | 8 |
| 992 | 1 | 1016837 | 1061 | 2.148 | 519 | 50.0 | 4.81 | 5.22 | 13.1 | 39 |
| 992 | 4 | 1021095 | 4103 | 6.291 | 663 | 52.5 | 4.82 | 5.41 | 85.2 | 5 |
| 992 | 16 | 1037641 | 16393 | 23.957 | 687 | 56.8 | 14.26 | 16.13 | 238.0 | 7 |

The 28 additions reached **1,037,801** total tokens in 1,147.44 s of client growth time[14]. All met `−12 ≤ gap ≤ 256`, with at most 43 previous tokens not covered[14]. The first session prompt is not part of that denominator[14][20]. The new marker appeared on 27/28 turns; both the initial and current codes appeared on 12/12 probes[14]. On turn 8 (a fill) the model described a stop sign instead of returning `D25971`, without any image input[14][20]. Presence of codes is not verification of the remaining advice or long-range reasoning.

| Zone | Median Gen, tok/s | +1K TTFT | +16K TTFT | +16K active reads |
|---|---:|---:|---:|---:|
| 256K | 61.8 | 1.059 s | 14.198 s | 0 GiB |
| 512K | 66.7 | 1.319 s | 17.350 s | 0 GiB |
| 768K | 62.4 | 1.640 s | 21.182 s | 6.50 GiB |
| 992K | 52.5 | 2.148 s | 23.957 s | 14.26 GiB |

These are medians of **three different prompts** per zone, not repeated trials[14]. From 512K to 768K the three TTFTs rose about 22–24%[14]. From 512K to 992K the +1K TTFT rose about 63%; even this small turn read 4.81 GiB of active KV[14]. In the observed sequence, the last turn with no reads ended at 726,426 tokens and the first with reads at 786,439 (fill 18)[14]. The planner’s resident estimate was 767,985[14][20]. This brackets an onset, not an exact hardware threshold. The prefix still hit; reading its spilled pages became expensive. Topic, draft acceptance, memory placement and other I/O can all affect timing.

## 7. What fit in 32 GiB

- With `--language-only`, Splash reported `vision=false`, text input only, 0 B of vision weights, zero image encodes and no occupied image cache[20]. A 256 MiB image-cache **budget** is not 256 MiB in use[20]. Model plan: 19,895,763,968 B target and 406,208,512 B draft[20]. Both shards are required: 911 tensors in the first; `per_layer_token_embd` alone in the second. Removing it would remove text data[20]. The separate visual projector was not installed; no measured before/after RAM saving is claimed.
- With auto expert placement the log reported 16,641 MiB of routed experts in memory[20]. The PLE table (10,986 MiB) remained file-backed on the external SSD with a 199 MiB row cache[20]. Splash used BF16 activations and INT8 cached states; the latter are not the KV dtype[20]. This is hybrid execution, not a RAM-only demonstration. Even when active spill reads were zero, persistent writes and PLE reads could occur.
- The Mirai package included 666 `vision_encoder.*` tensors (468,836,352 B of payload)[20]. The matching uzu source instantiates a vision model for nonempty `vision_config`[10][20]. Text prompts do not establish a vision-free runtime. Tensor bytes are not reclaimable resident memory, and the AR copy does not establish a second physical copy of those bytes.
- SL at 25G planned 602,097 resident tokens; SG at 26G planned 767,985[20]. The budget is not a cap on total process-group footprint[20]. At 9G NVFP4 the planner’s **disk** bound was 856,064, not the effective SN limit (its context flag was only 512K)[20]. Both 12G and 14G reached the model’s planned disk bound[19][20].
- Storage quota and **write allowance** differ. Splash documents a starting allowance equal to one quarter of the daily setting[9]. SL exhausted its 64G allowance; the shutdown log recorded a skipped restore point[20]. That was not a full SSD. SG at 96G had about 13.41 GiB of allowance left at the final snapshot[20]. Do not infer daily flash wear from a short run.

### System telemetry for SG

The measurement window lasted 1,148.376 s, spanning 5,038 samples, all normal pressure and nominal thermal state[15]. Swap used and swap-in/out deltas were zero[15]. Peak group physical footprint was **26.24 GiB**, maximum compressed memory 593.9 MiB and minimum estimated headroom 3.33 GiB[15]. These counters are not additive[15][16]. The full process lifetime in `sessions.csv` includes idle time outside this window[17].

| Counter | Read | Write |
|---|---:|---:|
| Internal SSD, whole device | 7.79 MiB | 21.22 MiB |
| External NVMe, whole device | 211.16 GiB | 11.85 GiB |
| Active spilled KV, engine | 139.31 GiB | — |

The third row is not added to the second. Per-request deltas can omit delayed writes. Device counts include background I/O, not NAND write amplification. The 51 disjoint telemetry bins reproduce the full-window totals[14][15][16]. Mirai process reads were not substituted for physical SSD totals.

## 8. Stops, interpretation and reproduction

The early Mirai series MD1 ended on a die-temperature watchdog[17]. Later MD2 completed the 192K and 256K stages under revised monitoring before a process budget stop[17]. MA272 stopped on system reserve[17]. None is a measured silicon limit; none of the incomplete attempts is counted as a successful run. The separate MQ 256K task was deferred after three checks[17]. SG completed its 28 turns before the service timebox expired[13][17][20]. An idle timeout or a stopped process is not evidence of successful session recovery.

**Practical takeaway.** Favor Mirai for first-input speed when the working set fits. Favor Splash NVFP4 for a growing, text-only history if external storage is acceptable. Start around 256–512K; extend for information value, not just because the API accepts it. No cold 1M, concurrency scaling, production SLA, sustained swapping, forced expert offload or application-level quality was established. No universal winner follows from these observations.

[Reproduction steps](REPRODUCE.md) include model pins, launch profiles, session order, cache preconditions and measurement definitions[18][19][22]. The release was assembled offline from saved records; no new inference[22]. All 158 reconstructible streaming message/tool hash pairs matched[22]. Two final 128K tool-result histories lack reusable call IDs and four forced calls have different receipts; their measurements remain labeled[12][20][22]. This verifies our input reconstruction, not the portability of the adapted client or repeatability on another Mac.

## 9. Language stability and output artifacts

**A marker pass can hide a language failure.** In `SN/k64-cold`, the model returned the expected identifier and later switched to English inside a Russian sentence, despite `Пиши по-русски` (“Write in Russian”)[11][21][25]. The 64K speed measurement and the marker check stand. Neither evaluated the language of the full answer.

### 9.1. Synthetic benchmark: 160 text outputs, not 164 prose samples

This is a retrospective audit of saved `content` fields, not new inference. The request table contains 164 completed measurements; four forced function calls have no comparable prose and are excluded[12][24]. All 160 remaining records were matched by session, case, input digest, output token count and finish reason. They comprise 79 Mirai and 81 Splash replies. Only 30 hit the 160-token generation cap; many others were deliberately codes, words or repeated characters, and some instructions were in English[12][21][24].

The mechanical pass found **zero Han characters and zero contiguous Cyrillic–Latin mixed words** in those 160 replies. Review of the Latin runs in context found three distinct events worth reporting[24][25][26]:

| Saved case | Minimal verbatim evidence | Interpretation |
|---|---|---|
| `SN/k64-cold` · 65,144 input · `length` | `Записывайте concentrations of all reagents used.` | Item 4 switched languages mid-sentence. The fragment had already ended before truncation. This is the clearest unrequested switch in otherwise Russian prose. |
| `SN/k128-warm` · 130,901 input · `stop` | `I cannot provide information based on the previous instructions.` | English refusal instead of the required single Russian word `Проверено`. The marker had been retrieved on the preceding turn. |
| `SG/turn08` · 344,173 input · `length` | `The image is a standard "Stop" sign` | Opening of an unrelated English image description. The request required only `D25971`; no image was present. This is a task failure with language drift, not a failed Russian essay. |

SN used NVFP4 with 25G/9G and SG 26G/14G. The second and third rows are the **same** failures already counted in the performance section, not new failed runs[12][14][19]. The four initial 64K calls shared the same message digest. Only SN had that English insertion, one observation per stack[11][24]. The filler contains Latin words and the tool schema is English, so the context was not monolingual[21]. The quoted strings were absent verbatim from their originating message arrays, checked offline against the archived hashes[12][25]. Neither the absence of a literal echo nor a high cache hit identifies a cause.

### 9.2. Separate Russian prose sample — do not pool with the benchmark

A second set consists of 21 saved Russian report outputs, three related seven-output variants of one underlying task, using Splash NVFP4 and the same Qwen4 + DFlash2 stack. There is no matched Mirai set. No source material, complete answers, case metadata or input hashes from that set are published. Only short, non-identifying lexical fragments are retained[25]. R1–R3 are neutral set labels; suffixes in the CSV group findings from the same output, not execution order.

| Set | Outputs with any listed flag | Han runs | Mixed words | English phrases | Hyphenated borderline |
|---|---:|---:|---:|---:|---:|
| R1 | 1/7 | 1 | 0 | 0 | 0 |
| R2 | 2/7 | 1 | 1 | 1 | 0 |
| R3 | 4/7 | 0 | 2 | 1 | 1 |

- Two Han spans, six characters: `类似情况` (“similar circumstances”) and `提及` (“mention”). These are Chinese expressions in Russian context. A Han code point alone would not identify the language[25][26].
- Three within-word instances: `заtechnicalного` in two distinct outputs and `informировать` once. There is no separator at the script boundary. The recurrence is not an independent replication on a fresh topic[25].
- English insertions: `preparation of` in the same answer as `提及`, and `departments performed well` in another. `Minor-риском` is a separate, debatable hyphenated form, **not** a contiguous mixed word[25].

This gives eight flags across seven outputs, or six affected outputs if the borderline case is omitted. The exact snippets were absent from the corresponding originating inputs (saved bodies or a hash-verified reconstruction for R1)[25]. Some generated text was subsequently passed to later steps. Input occurrences in those steps were not counted as new output defects. In particular, the repeated `заtechnicalного` arose in two outputs without that word in either originating input. Do not use these dependent examples as an incidence rate, a trend, or a ranking of the engines.

### 9.3. Detection, limitations and question for the maintainer

We counted contiguous Han runs and individual code points, then looked for uninterrupted alphabetic runs containing both Cyrillic and Latin letters. Digits, underscores, hyphens and apostrophes break runs. No transliteration, spelling repair or Unicode normalization preceded counting[26]. English prose was reviewed separately. Identifiers, acronyms, technical terms and conventional expansions such as `API`, `fuzzy matching` and `Variance Inflation Factor` were not classified as clear switches. `vanity-метрики` and `runbook'и` were treated as terminology or borrowing, not within-word fusions. Semantic classification is a judgment call, not an automatic error detector[24][26].

[Audit rows](data/language-audit.csv) include the four exclusions; [reviewed examples](data/language-examples.csv) preserve literal spellings. The [offline checker](scripts/check_language.py) verifies joins and counts. It was also checked locally against all 160 saved texts. Raw replies are not in this package, so an external reviewer cannot independently rescan the private set or reconstruct every original response[24][25][26].

**Question:** Have you seen these script fusions or English insertions under matched Russian prompts with speculation disabled versus enabled? Which controls would you use first to separate prompt/filler effects, chat template, tokenizer, quantization, speculative verification and KV reuse? Are there first-pass mitigations you trust before using the project’s [strict second-pass recipe](https://github.com/yushkevichv/qwen4-mac-tuning/blob/90d14890f4ca1e5e1f9b1222574daef9a501008e/text_repair_recipe.txt) with a manual diff[23]? We did not run a repair pass, isolate those factors or establish that any one caused these observations. For now, flag suspicious spans, preserve the original and review any edit for changes to numbers, identifiers, units, negation and meaning.

## Sources

[1] https://github.com/yushkevichv/qwen4-mac-tuning
[2] https://github.com/yushkevichv/qwen4-mac-tuning/tree/90d14890f4ca1e5e1f9b1222574daef9a501008e
[3] https://github.com/yushkevichv/qwen4-mac-tuning/tree/00eb8619bad58fc2a3664907a21ce94ee894368d
[4] https://github.com/trymirai/uzu/releases/tag/0.7.14
[5] https://github.com/incoai/splash/releases/tag/1.8.1
[6] https://huggingface.co/trymirai/Qwen4-35B-A3B-M/tree/4d3b9b022df37ee41034b8bf0f52a42b442197ec
[7] https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad
[8] https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe
[9] https://github.com/incoai/splash/blob/2589261feaeb32d6b50e64ae95ca90ea1c9f4e4d/docs/server.md
[10] https://github.com/trymirai/uzu/blob/085b9a3306a0c1521867f7cd5da1f6021141cf3d/crates/uzu-engine/src/engine/language_model/mod.rs
[11] data/engine-comparison.csv
[12] data/requests.csv
[13] data/tasks.csv
[14] data/growth.csv
[15] data/growth-window.csv
[16] data/telemetry.csv
[17] data/sessions.csv
[18] data/artifacts.csv
[19] config/profiles.json
[20] config/evidence.json
[21] scripts/workloads.py
[22] REPRODUCE.md
[23] https://github.com/yushkevichv/qwen4-mac-tuning/blob/90d14890f4ca1e5e1f9b1222574daef9a501008e/text_repair_recipe.txt
[24] data/language-audit.csv
[25] data/language-examples.csv
[26] scripts/check_language.py
