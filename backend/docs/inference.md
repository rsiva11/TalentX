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

Install an appropriate CPU/CUDA PyTorch wheel for the target machine. Piper
1.9+ uses `from piper_tts import PiperVoice`. Use the project's chosen
license review process: Piper is GPL-3.0-licensed, and each Hugging Face
checkpoint and voice has its own license. For Whisper, **ffmpeg** must be
installed and available on PATH.

The existing `.env` must contain valid MongoDB URI, JWT secret and Fernet
key. Copy the new **Phase 6 variables** from `.env.example`. Configuration
defaults to local CPU inference (slow for Phi); a sufficiently provisioned CUDA
machine is recommended. Check model-specific hardware requirements and licenses.

## Step-by-step model setup

1. **59 – caching:** ModelLoader lazily loads, reuses one in-process instance
   per selected model, and stores downloads under `HF_HOME`. Startup does not
   download models. Set `HF_HUB_OFFLINE=true` for an already-cached offline host.
2. **60 – SmolLM2:** `HuggingFaceTB/SmolLM2-1.7B-Instruct` (lightweight route).
3. **61 – Phi-3.5:** `microsoft/Phi-3.5-mini-instruct` (complex route, eager
   attention for broader hardware compatibility).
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
10. **68 – reliability:** shared bounded concurrency, exponential retry,
    independent timeout, explicit in-process model fallback. A timed-out thread
    retains its semaphore until it actually finishes; real thread cancellation
    is not possible.
11. **69 – benchmarking:** see below.
12. **70 – prompts:** immutable `app/prompts/templates/v1/*.jinja2`, registry,
    StrictUndefined rendering and SHA-256 version digest.

### Explicit model cache preparation

```powershell
python scripts/download_models.py --models smollm bge
python scripts/download_models.py --models phi
python scripts/download_models.py --models whisper
```

On Windows without Developer Mode, the download script uses a single worker
to avoid a Hugging Face symlink detection race and can safely fall back to
regular files. It downloads only Transformers/SentenceTransformers JSON,
safetensors and tokenizer files, **not the optional ONNX exports**.
This avoids an unnecessary multi-gigabyte ONNX download for SmolLM2.
If you previously received `WinError 1314`, **do not delete the existing
cache**: pull the fix and rerun the same download command. The Hub may
reuse already-fetched blobs; it may copy data on disks without symlink support.
Setting `HF_HUB_DISABLE_SYMLINKS_WARNING=1` merely hides the warning;
it does not grant Windows symlink privileges.

Phi is several GB; provision enough RAM/disk. To install Piper, follow the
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

For the default full-precision **CPU** loader, the benchmark conservatively
requires approximately **10 GiB currently available RAM** for SmolLM2 and
**22 GiB currently available RAM** for Phi. These are protective thresholds,
not measured requirements. Phi-3.5-mini has 3.8B parameters and is not a
sensible FP32 workload for a low-memory laptop. Low-RAM systems need a
separately integrated quantized model runtime or more capable compute.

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
`--max-new-tokens 16` (the safe default) to limit output length. Never run
both full-precision models simultaneously on a low-memory machine. For normal
app inference, resource-exhaustion failures and timeouts now suppress automatic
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
