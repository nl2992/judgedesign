# Compute budget

## Hardware (recorded in artifacts/manifests/hardware.json)
RTX 4060 Laptop, 8188 MiB VRAM; Windows 11; **~7.9 GB free disk** on C: (the binding constraint).
Locally cached HF models: Phi-4-mini-instruct, Qwen3-1.7B, Qwen2.5-1.5B/3B, SmolLM2-1.7B, OLMo-2-1B, Granite-3.3-2B, R1-Distill-Qwen-1.5B.
Not cached: Qwen3-4B, Gemma 3 4B, Llama 3.2 3B (each 6-9 GB in bf16: do NOT download full precision; use 4-bit GGUF/bnb ~2-3 GB each, after clearing disk).
No throughput/memory benchmark has been run yet. It is a Phase 1 gate (`scripts/benchmark_hardware.py` records hardware only).
No paid APIs. Codex-quota/luna-low-effort and hard `--max-calls` rules from the workspace memory apply to any LLM-judged stage.
All inference must write append-only, resumable caches under `artifacts/runs/<run_id>/` with a manifest (model revision, prompt version, seed, decoding).

## Pilot
30-pair factorial panel first (latency + evaluator validation), then 150 pairs x 3 rubrics x 2 orders x 3 judges x 2 reps = 5,400 calls, short verdict outputs, local small models (cached: Phi-4-mini, Qwen3-1.7B, Qwen2.5-3B).
