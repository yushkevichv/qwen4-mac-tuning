#!/usr/bin/env bash
# Verified launch recipes for Qwen4-35B-A3B on Apple Silicon (updated 2026-12-10).
# Run ONE engine at a time (default bind: 127.0.0.1:18437).
#
# Usage:
#   UZU_MODEL_DIR="<path/to/uzu-0.21.0>" ./run_recipes.sh uzu
#   ./run_recipes.sh splash
#   ./run_recipes.sh omlx
#   LLAMA_MODEL_GGUF="<path/to/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf>" ./run_recipes.sh llama
#   ./run_recipes.sh ollama
#
# Optional env overrides:
#   HOST=127.0.0.1  PORT=18437
#   UZU_VERBOSE_LOG=1 (adds --verbose-file-log for $XDG_CACHE_HOME/mirai/server/logs/*.log)
#   SPLASH_KV_FORMAT=int8 (or nvfp4)  SPLASH_OFFLINE=1 (set 0 on first run to download weights)
#   SPLASH_LANGUAGE_ONLY=1 (set 0 to enable Vision mmproj-BF16)
#   OMLX_MEMORY_GUARD_GB=28
#   LLAMA_CTX=70000  LLAMA_KV_TYPE=f16 (use q8_0 for 120K context)  LLAMA_DRAFT_MAX=2
#   OLLAMA_CTX=40000

set -euo pipefail

ENGINE="${1:-}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-18437}"

usage() {
  cat <<'EOF'
Usage: ./run_recipes.sh <uzu|splash|omlx|llama|ollama>

Examples:
  UZU_MODEL_DIR="<path/to/uzu-0.21.0>" ./run_recipes.sh uzu
  ./run_recipes.sh splash
  ./run_recipes.sh omlx
  LLAMA_MODEL_GGUF="<path/to/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf>" ./run_recipes.sh llama
  LLAMA_CTX=128000 LLAMA_KV_TYPE=q8_0 LLAMA_MODEL_GGUF="<path/to/model.gguf>" ./run_recipes.sh llama
  ./run_recipes.sh ollama
EOF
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
    SPLASH_BIN="${SPLASH_BIN:-splash}"
    SPLASH_MODEL="${SPLASH_MODEL:-unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M}"
    SPLASH_KV_FORMAT="${SPLASH_KV_FORMAT:-int8}"
    SPLASH_OFFLINE="${SPLASH_OFFLINE:-1}"
    SPLASH_LANGUAGE_ONLY="${SPLASH_LANGUAGE_ONLY:-1}"
    EXTRA_ARGS=()
    if [[ "$SPLASH_LANGUAGE_ONLY" == "1" ]]; then
      EXTRA_ARGS+=(--language-only)
    fi
    if [[ "$SPLASH_OFFLINE" == "1" ]]; then
      EXTRA_ARGS+=(--offline)
    fi
    exec "$SPLASH_BIN" serve \
      --model "$SPLASH_MODEL" \
      "${EXTRA_ARGS[@]}" \
      --host "$HOST" \
      --port "$PORT" \
      --max-memory 28G \
      --max-context 160K \
      --max-cache-disk 8G \
      --max-concurrent-requests 1 \
      --kv-format "$SPLASH_KV_FORMAT" \
      --state-format fp32 \
      --verify-rows all \
      --no-webui \
      --request-timeout 300
    ;;

  omlx)
    OMLX_BIN="${OMLX_BIN:-omlx}"
    OMLX_MEMORY_GUARD_GB="${OMLX_MEMORY_GUARD_GB:-28}"
    # Configure Qwen4-35B-A3B-oQ4e-mtp in ~/.omlx/model_settings.json with:
    #   qwen4_ple_ssd_offload=true, dflash_enabled=true, dflash_draft_model=<RadixArk/Qwen4-35B-A3B-Dflash2>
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
    # Note: in llama.cpp b13056, `-lzm auto` (on-demand mmap for eligible tensors) is enabled by default.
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
