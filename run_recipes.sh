#!/usr/bin/env bash
# Verified launch recipes for Qwen4-35B-A3B on Apple Silicon (v1.14, updated 2026-12-22).
# Run ONE engine at a time (default bind: 127.0.0.1:18437).
#
# Usage:
#   ./run_recipes.sh splash
#   SPLASH_MODEL_DIR="<path/to/oq3h>" SPLASH_DRAFT_MODEL="<path/to/DFlash2>" ./run_recipes.sh splash-oq3h
#   SPLASH_MAX_MEMORY=18G SPLASH_MAX_CONTEXT=70K SPLASH_MODEL_DIR="<path/to/oq3h>" ./run_recipes.sh splash-oq3h
#   SPLASH_MODEL_DIR="<path/to/ista_iq3_xxs>" SPLASH_DRAFT_MODEL="<path/to/DFlash2>" ./run_recipes.sh splash-ista
#   SPLASH_MODEL_DIR="<path/to/creejee_ud_q4_k_m>" ./run_recipes.sh splash-creejee
#   UZU_MODEL_DIR="<path/to/uzu-0.21.0>" ./run_recipes.sh uzu
#   ./run_recipes.sh omlx
#   LLAMA_MODEL_GGUF="<path/to/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf>" ./run_recipes.sh llama
#   ./run_recipes.sh ollama
#
# Optional env overrides:
#   HOST=127.0.0.1  PORT=18437
#   SPLASH_KV_FORMAT=int8 (or nvfp4)  SPLASH_STATE_FORMAT=fp32 (or bf16)
#   SPLASH_MAX_MEMORY=28G (use 18G on 24 GiB Macs with splash-oq3h)  SPLASH_MAX_CONTEXT=160K (70K for 18G)
#   SPLASH_GPU_SHARE="" (optional Energy Mode: 100 | 75 | 50)
#   SPLASH_OFFLINE=1 (set 0 on first run to download weights)  SPLASH_LANGUAGE_ONLY=1 (0 for Vision)
#   UZU_VERBOSE_LOG=1 (adds --verbose-file-log for $XDG_CACHE_HOME/mirai/server/logs/*.log)
#   OMLX_MEMORY_GUARD_GB=28
#   LLAMA_CTX=70000 (use 131072 + LLAMA_KV_TYPE=q8_0 for 120K context)  LLAMA_DRAFT_MAX=2
#   OLLAMA_CTX=40000

set -euo pipefail

ENGINE="${1:-}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-18437}"

usage() {
  cat <<'EOF'
Usage: ./run_recipes.sh <splash|splash-oq3h|splash-ista|splash-creejee|uzu|omlx|llama|ollama>

Examples:
  ./run_recipes.sh splash
  SPLASH_STATE_FORMAT=bf16 ./run_recipes.sh splash
  SPLASH_MODEL_DIR="<path/to/oq3h>" SPLASH_DRAFT_MODEL="<path/to/DFlash2>" ./run_recipes.sh splash-oq3h
  SPLASH_MAX_MEMORY=18G SPLASH_MAX_CONTEXT=70K SPLASH_MODEL_DIR="<path/to/oq3h>" ./run_recipes.sh splash-oq3h
  SPLASH_MODEL_DIR="<path/to/ista_iq3_xxs>" SPLASH_DRAFT_MODEL="<path/to/DFlash2>" ./run_recipes.sh splash-ista
  SPLASH_MODEL_DIR="<path/to/creejee_ud_q4_k_m>" ./run_recipes.sh splash-creejee
  UZU_MODEL_DIR="<path/to/uzu-0.21.0>" ./run_recipes.sh uzu
  ./run_recipes.sh omlx
  LLAMA_MODEL_GGUF="<path/to/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf>" ./run_recipes.sh llama
  LLAMA_CTX=131072 LLAMA_KV_TYPE=q8_0 LLAMA_MODEL_GGUF="<path/to/model.gguf>" ./run_recipes.sh llama
  ./run_recipes.sh ollama
EOF
}

run_splash() {
  local model="$1"
  local default_mem="$2"
  local default_ctx="$3"
  local default_offline="$4"

  local splash_bin="${SPLASH_BIN:-splash}"
  local kv_format="${SPLASH_KV_FORMAT:-int8}"
  local state_format="${SPLASH_STATE_FORMAT:-fp32}"
  local max_memory="${SPLASH_MAX_MEMORY:-$default_mem}"
  local max_context="${SPLASH_MAX_CONTEXT:-$default_ctx}"
  local offline="${SPLASH_OFFLINE:-$default_offline}"
  local language_only="${SPLASH_LANGUAGE_ONLY:-1}"
  local model_dir="${SPLASH_MODEL_DIR:-}"
  local draft_model="${SPLASH_DRAFT_MODEL:-}"
  local gpu_share="${SPLASH_GPU_SHARE:-}"

  local extra_args=()
  if [[ "$language_only" == "1" ]]; then
    extra_args+=(--language-only)
  fi
  if [[ -n "$model_dir" ]]; then
    extra_args+=(--model-dir "$model_dir")
  elif [[ "$offline" == "1" ]]; then
    extra_args+=(--offline)
  fi
  if [[ -n "$draft_model" ]]; then
    extra_args+=(--draft-model "$draft_model")
  fi
  if [[ -n "$gpu_share" ]]; then
    extra_args+=(--gpu-share "$gpu_share")
  fi

  exec "$splash_bin" serve \
    --model "$model" \
    "${extra_args[@]}" \
    --host "$HOST" \
    --port "$PORT" \
    --max-memory "$max_memory" \
    --max-context "$max_context" \
    --max-cache-disk 8G \
    --max-concurrent-requests 1 \
    --kv-format "$kv_format" \
    --state-format "$state_format" \
    --verify-rows all \
    --no-webui \
    --request-timeout 300
}

case "$ENGINE" in
  uzu)
    UZU_BIN="${UZU_BIN:-mirai-aarch64-apple-darwin}"
    UZU_MODEL_DIR="${UZU_MODEL_DIR:-<path/to/uzu-0.21.0>}"
    UZU_VERBOSE_LOG="${UZU_VERBOSE_LOG:-1}"
    if [[ "$UZU_MODEL_DIR" == "<path/to/uzu-0.21.0>" || "$UZU_MODEL_DIR" == "<path/to/uzu>" ]]; then
      echo "Error: set UZU_MODEL_DIR to your local Mirai-M 0.21.0 weights directory." >&2
      usage >&2
      exit 1
    fi
    UZU_EXTRA_ARGS=()
    if [[ "$UZU_VERBOSE_LOG" == "1" ]]; then
      UZU_EXTRA_ARGS+=(--verbose-file-log)
    fi
    exec "$UZU_BIN" server \
      --model "$UZU_MODEL_DIR" \
      --host "$HOST" \
      --port "$PORT" \
      --prefix-cache \
      "${UZU_EXTRA_ARGS[@]}"
    ;;

  splash)
    run_splash "${SPLASH_MODEL:-unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M}" "28G" "160K" "1"
    ;;

  splash-oq3h)
    # Splash 1.9.0 native 3-bit Trellis v2 (20.0 GiB fp at 28G/160K; 17-18 GiB fp at 18G/70K for 24 GiB Macs).
    # For local SPLASH_MODEL_DIR, cache tokenizer-compat once:
    #   hf download Qwen/Qwen4-35B-A3B --revision c93e56b88723044caa5fb44d752795e41f7a0cc8 --include "tokenizer-compat/*"
    run_splash "${SPLASH_MODEL:-Jundot/Qwen4-35B-A3B-oQ3h-mtp}" "28G" "160K" "0"
    ;;

  splash-ista)
    # Splash 1.9.0 + ISTA-DASLab GSQ-RCO-IQ3_XXS (3.25 bpw, 14.47 GiB shard 1 + symlinked Unsloth IQ4_NL PLE shard 2):
    # 173.5 tok/s (2K) / 150.5 tok/s (64K) in 18.0 GiB phys_footprint at 160K ctx (4/6 Harbor, 7/7 SQL; dirty RU / 0/10 1-shot).
    run_splash "${SPLASH_MODEL:-ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF:IQ3_XXS}" "28G" "160K" "0"
    ;;

  splash-creejee)
    # Splash 1.9.0 + CreeJee Swift Multilingual-Fix v2.0 (2026-12-20): 0 CJK / 0 hybrids in RU prose, 123-128 tok/s.
    run_splash "${SPLASH_MODEL:-CreeJee/Swift-Qwen4-35B-A3B-UD-Multilingual-Fix-GGUF:UD-Q4_K_M}" "28G" "160K" "0"
    ;;

  omlx)
    OMLX_BIN="${OMLX_BIN:-omlx}"
    OMLX_MEMORY_GUARD_GB="${OMLX_MEMORY_GUARD_GB:-28}"
    # Benchmarked on oMLX 0.8.6rc2 (same CLI for 0.8.7+).
    # Configure Qwen4-35B-A3B-oQ3h-mtp or Qwen4-35B-A3B-oQ4e-mtp in ~/.omlx/model_settings.json with:
    #   qwen4_ple_ssd_offload=true, dflash_enabled=true, mtp_enabled=false,
    #   dflash_draft_model=<path/to/incoai--Qwen4-35B-A3B-DFlash2>
    exec "$OMLX_BIN" serve \
      --headless \
      --memory-guard-gb "$OMLX_MEMORY_GUARD_GB" \
      --port "$PORT"
    ;;

  llama)
    LLAMA_BIN="${LLAMA_BIN:-llama-server}"
    LLAMA_MODEL_GGUF="${LLAMA_MODEL_GGUF:-<path/to/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf>}"
    LLAMA_CTX="${LLAMA_CTX:-70000}"
    LLAMA_KV_TYPE="${LLAMA_KV_TYPE:-f16}"
    LLAMA_DRAFT_MAX="${LLAMA_DRAFT_MAX:-2}"
    if [[ "$LLAMA_MODEL_GGUF" == "<path/to/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf>" ]]; then
      echo "Error: set LLAMA_MODEL_GGUF to your local GGUF shard 00001 path." >&2
      usage >&2
      exit 1
    fi
    # Note: in llama.cpp b13056/b13171, `-lzm auto` (on-demand mmap for PLE tensors) is enabled by default.
    exec "$LLAMA_BIN" \
      -m "$LLAMA_MODEL_GGUF" \
      --host "$HOST" \
      --port "$PORT" \
      -c "$LLAMA_CTX" \
      -np 1 \
      -ngl 99 \
      --flash-attn on \
      -ctk "$LLAMA_KV_TYPE" \
      -ctv "$LLAMA_KV_TYPE" \
      --no-webui \
      --no-reasoning-preserve \
      --spec-type draft-mtp \
      --spec-draft-n-max "$LLAMA_DRAFT_MAX"
    ;;

  ollama)
    OLLAMA_BIN="${OLLAMA_BIN:-ollama}"
    OLLAMA_CTX="${OLLAMA_CTX:-40000}"
    exec env \
      OLLAMA_FLASH_ATTENTION=1 \
      OLLAMA_CONTEXT_LENGTH="$OLLAMA_CTX" \
      "$OLLAMA_BIN" serve
    ;;

  *)
    usage
    exit 1
    ;;
esac
