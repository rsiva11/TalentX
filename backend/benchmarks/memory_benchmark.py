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


class OllamaMemorySampler:
    """Sample total Ollama-process RSS while GGUF text generation executes.

    May include unrelated Ollama activity; this is not model-only allocation.
    """

    def __init__(self):
        self.peak_rss_mb = None

    def sample(self):
        import psutil
        total = 0
        found = False
        for process in psutil.process_iter(["name", "memory_info"]):
            try:
                if "ollama" in (process.info["name"] or "").lower():
                    total += process.info["memory_info"].rss
                    found = True
            except (psutil.NoSuchProcess, psutil.AccessDenied, TypeError, AttributeError):
                continue
        if found:
            self.peak_rss_mb = max(self.peak_rss_mb or 0, round(total / 1048576, 2))

    def __enter__(self):
        from threading import Event, Thread
        self._stop = Event()
        self.sample()
        def poll():
            while not self._stop.wait(0.05):
                self.sample()
        self._thread = Thread(target=poll, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self._stop.set()
        self._thread.join(timeout=2)
        self.sample()
