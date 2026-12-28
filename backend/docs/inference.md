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

For **Windows CPU GGUF inference**, use the official
[Ollama for Windows](https://ollama.com/download/windows) application. The
default `INFERENCE_RUNTIME=ollama` accesses its loopback-only HTTP API.
No `llama-cpp-python` wheel is needed: some Windows wheels raise
`0xC000001D` (illegal CPU instruction) on processors without their compiled
instruction sets. `llama-cpp-python` remains an opt-in legacy runtime
(`INFERENCE_RUNTIME=gguf`) for hardware with a compatible wheel.

Only Whisper and BGE need their respective PyTorch dependencies; a CUDA
GPU is **not** required for Ollama CPU text inference. Piper
1.9+ uses `from piper_tts import PiperVoice`. Use the project's chosen
license review process: Piper is GPL-3.0-licensed, and each Hugging Face
checkpoint and voice has its own license. For Whisper, **ffmpeg** must be
installed and available on PATH.

The existing `.env` must contain valid MongoDB URI, JWT secret and Fernet
key. Copy the new **Phase 6 variables** from `.env.example`. Configuration
defaults to `INFERENCE_RUNTIME=ollama` and `INFERENCE_DEVICE=cpu` using
**4-bit Q4_K_M checkpoints**, 1024-token context, 3 CPU threads, 64-token
batching, and one concurrent request. This is a low-memory development
configuration, not a guarantee that every 16-GB laptop can run Phi.
For optional full-precision inference on a larger machine, explicitly set
`INFERENCE_RUNTIME=transformers`.

## Step-by-step model setup

1. **59 – caching:** ModelLoader uses local Ollama handles on Windows and
   passes `keep_alive=0` so Ollama releases weights after each response.
   For the opt-in native GGUF runtime, the model loader maintains one active
   model. BGE/Whisper keep their separate HF caches. Nothing downloads at
   API startup. Set `HF_HUB_OFFLINE=true` after downloads if desired.
2. **60 – SmolLM2:** `HuggingFaceTB/SmolLM2-1.7B-Instruct` using official
   `HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF` Q4_K_M (about 1.06 GB on disk).
3. **61 – Phi-3.5:** `microsoft/Phi-3.5-mini-instruct` using
   `bartowski/Phi-3.5-mini-instruct-GGUF` Q4_K_M
   (about 2.39 GB on disk). Neither checkpoint is copied to Git.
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
10. **68 – reliability:** Ollama and GGUF each permit one concurrent text
    generation; no automatic retries or cross-model fallbacks on the low-memory
    runtime. Other runtimes retain bounded retries and fallback. A timed-out
    Python worker is not force-cancelled; Ollama handles native execution in
    a separate process rather than in a Python llama-cpp wheel.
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

For the default **Ollama/GGUF Q4_K_M CPU** profiles, the protective preflight requires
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
`--max-new-tokens 16` (the safe default) to limit output length. The Ollama integration uses `keep_alive=0` and serializes calls; the native
GGUF loader also prevents both language models staying resident at once.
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

For Ollama, the report also includes `ollama_process_rss_peak_mb`: a best-effort 50 ms sampled peak of all local Ollama-named processes during generation. It can include other Ollama jobs and is not a precise memory attribution to one model. `process_rss_mb` remains Python-worker-only. The sampler may return null if no matching process is observable. Do not interpret either memory metric as verified peak total system RAM usage.\n\nThe synthetic quality checks cannot establish hiring fairness or recruitment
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
3. Ensure `backend/.env` contains `INFERENCE_RUNTIME=ollama`,
   `INFERENCE_DEVICE=cpu`, and `INFERENCE_GGUF_CONTEXT_TOKENS=1024`.
4. Install the official Ollama Windows app and launch its local server.
   Run `python scripts/setup_ollama_models.py --models smollm` to register the
   already-downloaded SmolLM2 GGUF. Optionally register Phi later.
5. Check `python scripts/check_inference_runtime.py`, then run
   `python scripts/run_benchmarks.py --models smollm --iterations 1`.

**Always inspect actual Windows Task Manager RAM and CPU load.** File sizes
are not model memory footprints. A 16-GB laptop with 5.98 GiB free may run
SmolLM2 Q4 comfortably, while Phi Q4 may still cause paging/lag if other
software occupies memory. If free RAM drops below the preflight threshold,
the benchmark skips loading automatically.

## Resolve Windows `0xC000001D`: Ollama CPU runtime (recommended)

`0xC000001D` is Windows `STATUS_ILLEGAL_INSTRUCTION` and can occur when a
native `llama-cpp-python` wheel uses unavailable CPU instructions. This is
not an out-of-memory exception and redownloading the GGUF file does not fix it.
The Ryzen 5 7520U supports AVX2 but not every newer instruction set a wheel
may have been compiled for.

The existing SmolLM2 Q4_K_M checkpoint can be **reused** from
`storage/models/gguf/smollm/` without downloading it again.

1. Install Ollama from https://ollama.com/download/windows and launch it.
   Verify PowerShell command `ollama --version`. Ollama must serve
   `http://127.0.0.1:11434` locally.
2. In `backend/.env`, explicitly replace any old `INFERENCE_RUNTIME=gguf`
   with `INFERENCE_RUNTIME=ollama`; set `INFERENCE_DEVICE=cpu`.
3. Register the downloaded checkpoint:

```powershell
cd D:\TalentX\backend
python scripts/setup_ollama_models.py --models smollm
python scripts/check_inference_runtime.py
python scripts/run_benchmarks.py --models smollm --iterations 1
```

4. Only if that succeeds and Windows has enough free memory:

```powershell
python scripts/download_models.py --models phi
python scripts/setup_ollama_models.py --models phi
python scripts/run_benchmarks.py --models phi --iterations 1
```

`setup_ollama_models.py` creates an Ollama model tag from the **specific
allowlisted local GGUF file**; no extra model checkpoint is downloaded by the
script. Ollama may import/copy model data to its own content-addressed storage,
requiring additional disk space. A 404 response from the Ollama API usually
means the tag was not created yet.

The provider sends `num_gpu=0`, `num_thread=3`, `num_ctx=1024`, and
`keep_alive=0` to request conservative CPU execution and immediate model
unloading. It uses only loopback port 11434 and cannot call the Ollama cloud
endpoint. Keep Ollama bound to loopback and do not expose this port over LAN.

If Ollama itself fails with an illegal instruction, its supported CPU backends
can be selected using `OLLAMA_LLM_LIBRARY=cpu`; this requires restarting
the Ollama application after setting the variable. See
https://docs.ollama.com/troubleshooting for Windows details.
Real runtime success on your CPU still requires the local smoke test.

### Phi GGUF downloader fix

The `INFERENCE_RUNTIME=ollama` download branch now selects the same Q4_K_M
file as `INFERENCE_RUNTIME=gguf`. Earlier releases incorrectly treated
`ollama` as `transformers`, logging `Cached phi` after fetching unrelated
safetensors metadata. Pull the latest `main` before downloading Phi:

```powershell
git pull --ff-only origin main
cd backend
python scripts/download_models.py --models phi
python scripts/setup_ollama_models.py --models phi
python scripts/check_inference_runtime.py
```

There is no need to erase any existing Hugging Face cache or redownload
SmolLM2. Do not benchmark Phi until available system memory exceeds the
configured 4.75 GiB preflight threshold, and close other applications first.

### Phi Q4_K_M source correction (23 December 2026)

The `tensorblock/Phi-3.5-mini-instruct-GGUF` repository's live files
no longer include the Q4_K_M checkpoint despite its older model card listing
that file. TalentX now uses the verified
`bartowski/Phi-3.5-mini-instruct-GGUF` checkpoint named
`Phi-3.5-mini-instruct-Q4_K_M.gguf` (2.39 GB). The model identity remains
Microsoft Phi-3.5-mini-instruct. Run the updated downloader before registering
it in Ollama. If Hugging Face later removes the approved checkpoint, the
script reports a missing source rather than silently choosing a different
quantization.

### Step 64 — BGE embeddings runtime smoke test

The CPU-only smoke script exercises the existing BGEEmbeddingProvider and
ModelLoader, independently of Ollama. It checks 384 dimensions, 1.0-normalized
vectors and one simple text-retrieval ranking; it does not validate real
recruitment relevance or generate candidate rankings.

```powershell
cd D:\\TalentX\\backend
python scripts/download_models.py --models bge
python scripts/check_bge_embeddings.py
```

To avoid system lag, the smoke script refuses to load BGE when less than 2 GiB
physical RAM is available. It does not load SmolLM2 or Phi. When this passes,
proceed to a separate local ChromaDB persistence and tenant-isolation check.

### Step 65 — Local ChromaDB persistence and tenant isolation smoke test

After BGE passes, run:

```powershell
python scripts/check_chromadb.py
```

The script uses BGE to embed **synthetic** job-related text in a **temporary**
ChromaDB index, checks tenant A and B isolation, reopens the index to validate
persistence, and checks that deleting A does not delete B. This does not touch
MongoDB or the production Chroma index (`storage/chromadb`). Only run with at
least 2 GiB physical RAM available. Real MongoDB-to-Chroma ingestion and live
recruitment permissions still require separate end-to-end tests.

### Step 62 — Whisper Base Windows speech-to-text smoke test

The script uses **Windows System.Speech** to synthesize a short, generic English
recruitment phrase into a temporary WAV. Whisper Base transcribes that WAV via
TalentX's existing WhisperProvider and the installed ffmpeg. It checks a
non-sensitive word rather than requiring exact punctuation or brand spelling.
No microphone or personally identifying recordings are needed.

```powershell
cd D:\TalentX\backend
ffmpeg -version
python scripts/download_models.py --models whisper
python scripts/check_whisper.py
```

If ffmpeg is missing, install a Windows ffmpeg executable and ensure its folder
is on PATH; reopen the terminal. If Windows System.Speech is unavailable,
supply a short WAV of someone speaking the word "recruitment":
`python scripts/check_whisper.py --audio C:\path\sample.wav`.
A 2 GiB free physical-memory preflight prevents loading Whisper when the
laptop is already under heavy memory pressure. The script uses a temporary
directory; it does not record from your microphone and does not load Ollama.

### Step 63 — Piper TTS smoke test

The configured voice is the allowlisted Rhasspy English (US) Lessac medium
ONNX voice. Download both the ONNX weights and matching JSON configuration,
then call TalentX's real PiperProvider and validate the generated WAV structure.
No personal audio is used, and this does not depend on Ollama or the microphone.

```powershell
cd D:\TalentX\backend
python scripts/download_piper_voice.py
python scripts/check_piper.py
start storage\tests\piper_smoke.wav
```

The WAV output is synthetic and stored at `storage/tests/piper_smoke.wav`.
The source voice artifacts are from
https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium .
Review the Piper software and specific voice model licenses before deployment.
The test enforces a 2 GiB free-RAM threshold and verifies the mono WAV sample
rate, positive frame count and duration, but intelligibility still requires
listening to the recording.
