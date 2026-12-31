"""Hard cap for the full local MCP lifecycle, including initialization."""
def bounded_timeout(seconds):
    if type(seconds) is not int or seconds <= 0:
        raise ValueError("MCP_INVALID_TIMEOUT")
    return min(seconds, 120)
