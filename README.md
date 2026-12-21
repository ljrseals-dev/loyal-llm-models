# Loyal 6GB Runtime Patch

**Official llama.cpp patch and instructions for running [LoyalAI/loyal-6gb](https://huggingface.co/LoyalAI/loyal-6gb)**

Loyal 6GB is a 27B-parameter ternary model (mostly TQ1_0 weights) derived from Qwen3.8-27B. Almost every decoder weight is stored as −1, 0 or +1 in a **rotated / Hadamard basis** with `explicit-post` sign mode. Stock llama.cpp cannot load it correctly.

This repository packages the exact patch and base commit published by Loyal AI so you can build a working runtime.

## Model

| Item | Value |
|------|-------|
| Hugging Face | [LoyalAI/loyal-6gb](https://huggingface.co/LoyalAI/loyal-6gb) |
| File | `loyal-6gb.gguf` (6 163 839 520 bytes) |
| SHA-256 | `fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079` |
| Parameters | 26.90 B |
| Context | 262 144 tokens |
| Decoder | TQ1_0 ternary (rotated basis) ≈ 5.13 GB |
| Output head | Q3_K ≈ 0.55 GB |
| Embeddings | Q2_K ≈ 0.42 GB |
| License | Apache-2.0 |

## What the patch does

The weights are stored after a block-wise Hadamard / Sylvester-Walsh transform with an `explicit-post` sign mode that stock llama.cpp does not understand.

The patch (`llama-cpp-explicit-post.patch`) adds support for:

- The `explicit-post` sign mode in the conversion and loading paths
- Correct application of the inverse transform (and signs) when the model is loaded
- Necessary CUDA / ggml support for the TQ1_0 format under this transform

Without the patch the model either refuses to load or produces garbage output.

Base commit (must be used):

```
1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c
```

(Contents of `llama-cpp-base-commit.txt`)

## How to apply the patch

```bash
# 1. Download the model
hf download LoyalAI/loyal-6gb --local-dir loyal-6gb
# Verify
echo "fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079  loyal-6gb/loyal-6gb.gguf" | sha256sum -c -

# 2. Clone llama.cpp and check out the exact base commit
git clone https://github.com/ggml-org/llama.cpp
cd llama.cpp
git checkout 1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c

# 3. Apply the patch from this repository
git apply /path/to/this-repo/llama-cpp-explicit-post.patch

# 4. Build (CUDA example)
cmake -B build -DGGML_CUDA=ON
cmake --build build -j --target llama-server

# 5. Run
./build/bin/llama-server \
  --model ../loyal-6gb/loyal-6gb.gguf \
  --alias loyal \
  --ctx-size 262144 \
  --gpu-layers 99 \
  --flash-attn on \
  --jinja \
  --reasoning-format deepseek \
  --temp 1.0 \
  --top-p 0.95 \
  --top-k 20 \
  --min-p 0 \
  --presence-penalty 1.5 \
  --host 127.0.0.1 \
  --port 8080
```

For CPU-only builds omit `-DGGML_CUDA=ON` and use `--gpu-layers 0`.

### Recommended sampling (from the model card)
- Presence penalty **1.5** (important for tool-calling stability)
- Temperature 1.0
- top-p 0.95
- top-k 20
- min-p 0

Thinking mode is on by default. Disable per-request with:
```json
"chat_template_kwargs": {"enable_thinking": false}
```

## Alternative: faster PTQ1_0 repack

A community lossless repack exists that rewrites the TQ1_0 blocks into PTQ1_0 (scale every 128 weights instead of 256) for PrismML’s CUDA kernels:

- https://huggingface.co/DogukanUrker/loyal-6gb-PTQ1_0-GGUF
- Reported ~44 tok/s decode on RTX 3060 vs ~18 tok/s with the official patch.

That path requires the PrismML fork + its own small loader patch. This repository focuses on the **official** Loyal AI patch.

## Files in this repository

| File | Purpose |
|------|---------|
| `llama-cpp-base-commit.txt` | Exact commit hash the patch was written against |
| `llama-cpp-explicit-post.patch` | The official patch that adds `explicit-post` support |
| `README.md` | This file |

## Provenance

- Patch and commit taken directly from the official model repository:  
  https://huggingface.co/LoyalAI/loyal-6gb (directory `runtime/`)
- Model card and recommended flags also taken from the same source.
- No modifications were made to the patch itself.

## Notes / Limitations

- The patch is commit-specific. Applying it to a different llama.cpp revision will usually fail.
- Full 262 k context requires substantial KV-cache memory (only 16 of 64 layers keep a full KV cache, but it is still large).
- Stock Ollama, LM Studio, and unpatched llama.cpp builds will reject or mis-decode the file.

---

Apache-2.0 (same as the model). The patch is provided as published by Loyal AI.
