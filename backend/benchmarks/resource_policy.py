"""Conservative benchmark memory gate. Never attempt oversized CPU weights by default.

These are protective *estimates*, not claimed measured hardware requirements.
FP32 weights alone use roughly 6.8 GB for SmolLM2-1.7B and 15.2 GB for
Phi-3.5-mini. Extra headroom covers temporary loading allocations, tokens,
operating system memory, and other applications.
"""


class InsufficientMemory(RuntimeError):
    """The benchmark is unsafe with current available physical memory."""


# Available physical RAM (GiB), not total installed RAM.
CPU_AVAILABLE_GIB = {"smollm": 10.0, "phi": 22.0}
# Safety margins for 4-bit GGUF CPU models with a 1024-token context.
# These are available-RAM gates, not quantized checkpoint file sizes.
GGUF_CPU_AVAILABLE_GIB = {"smollm": 3.0, "phi": 4.75}
GPU_FREE_GIB = {"smollm": 5.0, "phi": 10.0}


def check_headroom(
    model: str, device: str, *, system_available_gib: float | None = None,
    gpu_free_gib: float | None = None,
    runtime: str = "transformers",
) -> dict:
    if runtime not in ("transformers", "gguf", "ollama"):
        raise ValueError("Unknown inference runtime")
    if runtime in ("gguf", "ollama") and device != "cpu":
        raise ValueError("The quantized laptop profile requires CPU")
    if model not in CPU_AVAILABLE_GIB:
        raise ValueError("Unknown benchmark model")
    if device not in {"cpu", "cuda"}:
        raise ValueError("Device must resolve to cpu or cuda")
    if system_available_gib is None:
        try:
            import psutil
        except ImportError as exc:
            raise InsufficientMemory(
                "Install psutil (requirements-inference.txt) to enable safe RAM checks"
            ) from exc
        system_available_gib = psutil.virtual_memory().available / (1024 ** 3)
    if device == "cpu":
        required_gib = (
            GGUF_CPU_AVAILABLE_GIB[model] if runtime in ("gguf", "ollama")
            else CPU_AVAILABLE_GIB[model]
        )
        if system_available_gib < required_gib:
            raise InsufficientMemory(
                f"{model} CPU benchmark needs approximately {required_gib:g} GiB "
                f"free physical RAM as a safety margin; only "
                f"{system_available_gib:.1f} GiB is currently available. "
                "Close other applications or use a better-provisioned machine. "
                "Close other applications or reduce other memory usage; "
                "the check is a protective estimate, not a guarantee."

            )
    else:
        if system_available_gib < 3:
            raise InsufficientMemory(
                f"Only {system_available_gib:.1f} GiB physical RAM available; "
                "GPU inference still needs CPU memory for initialization."
            )
        if gpu_free_gib is None:
            try:
                import torch
                if not torch.cuda.is_available():
                    raise InsufficientMemory("CUDA device is unavailable")
                gpu_free_gib = torch.cuda.mem_get_info()[0] / (1024 ** 3)
            except ImportError as exc:
                raise InsufficientMemory("PyTorch CUDA support is not installed") from exc
        if gpu_free_gib < GPU_FREE_GIB[model]:
            raise InsufficientMemory(
                f"{model} needs approximately {GPU_FREE_GIB[model]:g} GiB free GPU "
                f"memory as a safety margin; {gpu_free_gib:.1f} GiB is available."
            )
    return {
        "device": device,
        "free_system_memory_gib": round(system_available_gib, 2),
        "free_gpu_memory_gib": round(gpu_free_gib, 2) if device == "cuda" else None,
    }
