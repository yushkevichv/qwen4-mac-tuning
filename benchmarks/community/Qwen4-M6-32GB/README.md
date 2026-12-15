# Qwen4-35B-A3B • Mac mini M6 / 32 GiB

**15 December 2026** · Mirai / uzu 0.7.14 and Splash 1.8.1 · Supporting measurements for [qwen4-mac-tuning](https://github.com/yushkevichv/qwen4-mac-tuning).

[English engineering report](REPORT.en.md) • [Инженерный отчёт на русском](REPORT.ru.md) • [Reproduction guide](REPRODUCE.md) • [CSV definitions](DATA.md)

On the common 128K workload, Mirai-M DFlash returned its first token in **57.36 s** versus **96.28 s** for Splash NVFP4. A different Splash profile completed a seven-step tool task at **512K**. Going beyond that cost increasingly more SSD reads per turn even when the prefix was retained.

**Do not combine these runs:**

| ID | What was measured | What to cite |
|---|---|---|
| SL, 25G | Cached capacity extension | 1,048,150 total = 1,048,127 input (786,208 cached) + 23 output. Not cold. |
| SG, 26G | One growing history | 1,037,801 total, reuse 28/28, marker checks 27/28. Zero swap in the measured window. |
| SL, 25G | Full seven-step check | Passed through 512K. Not attempted above 512K. |

**Ключевое различие:** 1 048 150 токенов — частично кэшированный запрос, не холодный ввод. 1 037 801 — другая серия с накоплением истории. Для длительного текстового диалога разумная исходная цель по этим данным — 256–512K, а не 1M. Ни один результат не доказывает универсальный предел или гарантированное качество.

![Measured latency and spill traffic](figures/context-cost.svg)

### Start with the data

- [Matched first prompts and cache follow-ups](data/engine-comparison.csv) • [all 164 recorded measurement calls](data/requests.csv) • [QA and tool tasks](data/tasks.csv).
- [Continuous history](data/growth.csv) • [window totals](data/growth-window.csv) • [telemetry bins](data/telemetry.csv) • [session outcomes and stops](data/sessions.csv).
- [Upstream pins](data/artifacts.csv) • [normalized launch arguments](config/profiles.json) • [runtime evidence](config/evidence.json) • [synthetic scenario definitions](scripts/workloads.py).

### Language stability and output artifacts · Языковая стабильность

See §9 in [English](REPORT.en.md#9-language-stability-and-output-artifacts) or [Russian](REPORT.ru.md#9-языковая-стабильность-и-артефакты-генерации). One answer passed its marker check but switched to English within a Russian sentence. The synthetic benchmark had no Han or fused Cyrillic–Latin words. Those were found in a **separate**, related prose sample. Do not combine these denominators or infer an engine effect. [Per-call audit](data/language-audit.csv) · [Minimal excerpts](data/language-examples.csv).

В разделе 9 разделены 160 текстовых ответов технического теста и 21 отдельный текст. Вторая выборка представлена только обезличенными лексическими фрагментами и счётчиками. Повторной генерации и исправления ответов не было.

### Offline verification

From a clean extraction, Python 3.10+, no server required:

```sh
python3 -IB scripts/verify.py
```

The measurements were not rerun for this release. `scripts/replay.py run` is a **separate opt-in** client for a future supervised test; large contexts may incur substantial I/O. It is not needed for verification. No engine code, model weights, real conversations or raw host logs are included. Upstream artifacts retain their own licensing terms.
