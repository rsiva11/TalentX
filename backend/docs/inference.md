# TalentX Phase 6 — local Hugging Face inference

**Scope:** steps 59–70. This change implements and tests the local integration
boundaries. Large model checkpoints are **not included in Git** and have
**not** been downloaded or benchmarked in CI. Offline unit checks prove wiring,
routing, contracts, tenant filters and failover; only real-weight runs establish
production latency/quality.

## Install (Python 3.12)

```powershell
cd D:\TalentX\backend
uv sync
uv pip install -r requirements-inference.txt
```

For the **recommended quantized CPU inference** on a Windows Ryzen laptop,
install a prebuilt `llama-cpp-python` CPU wheel (do not compile it on a low-RAM
machine):

```powershell
uv pip install --only-binary llama-cpp-python "llama-cpp-python>=0.3,<1" --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

If there is no wheel for your exact Windows/Python installation, the command
will fail safely without compiling; see the upstream installation instructions.
`llama-cpp-python` can be installed separately from PyTorch and Transformers.
Only Whisper and BGE need those respective dependencies; a GPU build of Torch
is **not** required for GGUF text inference. Piper
1.9+ uses `from piper_tts import PiperVoice`. Use the project's chosen
license review process: Piper is GPL-3.0-licensed, and each Hugging Face
checkpoint and voice has its own license. For Whisper, **ffmpeg** must be
installed and available on PATH.

The existing `.env` must contain valid MongoDB URI, JWT secret and Fernet
key. Copy the new **Phase 6 variables** from `.env.example`. Configuration
defaults to `INFERENCE_RUNTIME=gguf` and `INFERENCE_DEVICE=cpu` using
**4-bit Q4_K_M checkpoints**, 1024-token context, 3 CPU threads, 64-token
batching, and one concurrent request. This is a low-memory development
configuration, not a guarantee that every 16-GB laptop can run Phi.
For optional full-precision inference on a larger machine, explicitly set
`INFERENCE_RUNTIME=transformers`.

## Step-by-step model setup

1. **59 – caching:** ModelLoader lazily loads language models from local GGUF
   files under `storage/models/gguf`, and releases the previous language model
   when switching. BGE and Whisper retain their separate Hugging Face caches
   under `HF_HOME`. Nothing downloads at API startup. Set
   `HF_HUB_OFFLINE=true` after the initial downloads if desired.
2. **60 – SmolLM2:** `HuggingFaceTB/SmolLM2-1.7B-Instruct` using official
   `HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF` Q4_K_M (about 1.06 GB on disk).
3. **61 – Phi-3.5:** `microsoft/Phi-3.5-mini-instruct` using
   `tensorblock/Phi-3.5-mini-instruct-GGUF` Q4_K_M
   (about 2.23 GB on disk). Neither checkpoint is copied to Git.
4. **62 – Whisper:** `whisper.load_model("base")`; requires ffmpeg.
5. **63 – Piper:** Download `en_US-lessac-medium.onnx` and its matching
   `.onnx.json` into `storage/models/piper/`; configure `PIPER_VOICE_PATH`.
   The server never downloads a voice automatically.
6. **64 – BGE:** `BAAI/bge-small-en-v1.5`, normalized 384-dimensional
   embeddings; short queries receive the recommended retrieval prefix.
7. **65 – Chroma:** Derived, tenant-filtered cosine vector index at
   `storage/chromadb`. MongoDB remains authoritative for identities,
   recruitment and source documents; remove/reindex vectors when their Mongo
   source changes. Do not store raw candidate PII in a vector index.
8. **66 – routing:** deterministic keyword/size thresholds or explicit internal
   complexity; only the two approved local text models may be selected.
9. **67 – JSON:** `InferenceGateway.generate_json(prompt, PydanticModel)`
   with strict Pydantic validation. Invalid JSON is rejected, not silently
   repaired or trusted as a hiring decision.
10. **68 – reliability:** GGUF permits only one concurrent generation;
    no retries or cross-model fallback are attempted on the low-memory runtime.
    Other runtimes retain bounded retries and fallback. A timed-out thread
    retains its semaphore until it finishes; Python cannot forcibly stop it.
11. **69 – benchmarking:** see below.
12. **70 – prompts:** immutable `app/prompts/templates/v1/*.jinja2`, registry,
    StrictUndefined rendering and SHA-256 version digest.

### Explicit model cache preparation

```powershell
python scripts/download_models.py --models smollm bge
python scripts/download_models.py --models phi
python scripts/download_models.py --models whisper
```

The first two commands download only one Q4_K_M `.gguf` file per model, using
Hugging Face Hub's `local_dir` path; they do **not** download full-precision
PyTorch checkpoints or ONNX exports. If you previously downloaded 3+ GB
Transformers weights, leave that separate cache untouched while switching
runtimes. Do not delete it unless you intentionally wish to reclaim disk
space after verifying the GGUF setup. On Windows, `local_dir` avoids the
multi-file cache symlink workflow which previously raised `WinError 1314`.
For legacy Transformers downloads, the script retains the filtered single-
worker download path.

Phi can still use substantial RAM during inference. To install Piper, follow the
upstream Piper voice download instructions and place the corresponding
`.onnx` + `.onnx.json` under `backend/storage/models/piper/`.
Once downloaded, set `HF_HUB_OFFLINE=true` for an offline deployment.
Run no download commands in GitHub CI.

### Admin-only smoke endpoints

All diagnostic endpoints require a verified **TalentX platform administrator**:

- `GET /api/v1/platform/inference/models` — read configured IDs/cache state,
  without loading weights.
- `POST /api/v1/platform/inference/generate` — text inference.
- `POST /api/v1/platform/inference/json` — strict structured summary example.
- `POST /api/v1/platform/inference/transcribe` — bounded audio to text.
- `POST /api/v1/platform/inference/speak` — Piper output as WAV.

For example, call `/generate` with:
```json
{"prompt":"Write a neutral job description headline.","complexity":"lightweight","max_new_tokens":80}
```

These are *diagnostics*, not authorization to use AI for candidate ranking,
selection or rejection. Calling recruitment services must enforce access
permissions, PII protection, bias auditing and human review. No employee or
payroll management endpoints are added.

### Benchmarks (run on the actual target hardware)

**Low-memory Windows safety:** The default command benchmarks **SmolLM2 only**.
Each model now runs in its **own subprocess** (memory is reclaimed when that
process exits). A run never retries model loading and never switches models
through gateway fallback. It measures cold-load time separately from generation
latency. If available RAM is too low, that model is **skipped** and the report
clearly says why, rather than repeatedly loading checkpoints.

For the default **GGUF Q4_K_M CPU** loader, the protective preflight requires
approximately **3.0 GiB currently available RAM** for SmolLM2 and
**4.75 GiB currently available RAM** for Phi. These thresholds are conservative
estimates, not a guarantee against system lag. The old FP32 Transformers
loader still requires 10 GiB/22 GiB respectively. Both thresholds are applied
before any actual model load, including non-benchmark inference.

```powershell
# Check available physical RAM before the run (GiB):
(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB

# Begin with just one model and one iteration (3 synthetic questions):
python scripts/run_benchmarks.py --models smollm --iterations 1

# Only on a computer with sufficient available RAM:
python scripts/run_benchmarks.py --models phi --iterations 1
```

The script enforces a 600-second hard subprocess timeout per model by default;
`--timeout-seconds` changes that limit. Use
`--max-new-tokens 16` (the safe default) to limit output length. The default GGUF loader never keeps both language models in memory at once.
For normal API inference, resource-exhaustion failures and timeouts suppress
retries/fallback, since timed-out inference threads cannot be force-killed.

```powershell
# Optional, if your hardware can safely benchmark both in separate processes:
python scripts/run_benchmarks.py --models smollm phi --iterations 1
```

Outputs `benchmarks/results/phase6.json` with per-model success/skip/failure status and real synthetic factual
quality match rate, p50/p95 response latency, process RAM, CUDA allocated
memory and completion token throughput. The script exits nonzero when a model
could not be measured. **No made-up benchmark values are included.**

The synthetic quality checks cannot establish hiring fairness or recruitment
accuracy. Add separate validated, consented benchmarks and human review before
using any output in hiring workflows.

### CI tests

```powershell
python -m unittest discover -s tests -p "test_phase6_*.py" -v
```

CI runs offline mocks; it does not assert that weights, GPU drivers, audio
codecs, SMTP, MongoDB or real Chroma persistence are operational.

### Low-RAM checklist (16 GB laptop; ~5.98 GiB currently free)

1. Close any earlier benchmark process and other memory-intensive applications.
2. From `D:\TalentX`, run `git pull --ff-only origin main`.
3. Ensure `backend/.env` contains `INFERENCE_RUNTIME=gguf`,
   `INFERENCE_DEVICE=cpu`, and `INFERENCE_GGUF_CONTEXT_TOKENS=1024`.
4. Install the Windows CPU wheel above. Download SmolLM2 GGUF first,
   then optionally Phi if you have adequate free RAM.
5. Run `python scripts/run_benchmarks.py --models smollm --iterations 1`
   before benchmarking Phi separately.

**Always inspect actual Windows Task Manager RAM and CPU load.** File sizes
are not model memory footprints. A 16-GB laptop with 5.98 GiB free may run
SmolLM2 Q4 comfortably, while Phi Q4 may still cause paging/lag if other
software occupies memory. If free RAM drops below the preflight threshold,
the benchmark skips loading automatically.
