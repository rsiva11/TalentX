"""Peak resident memory and optional CUDA allocated memory (MB)."""


def memory_snapshot() -> dict:
    try:
        import psutil
        ram = psutil.Process().memory_info().rss / 1048576
    except ImportError:
        ram = None
    try:
        import torch
        gpu = torch.cuda.max_memory_allocated() / 1048576 if torch.cuda.is_available() else None
    except ImportError:
        gpu = None
    return {
        "process_rss_mb": round(ram, 2) if ram is not None else None,
        "cuda_peak_allocated_mb": round(gpu, 2) if gpu is not None else None,
    }
