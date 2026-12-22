"""Shared by the other scripts, not a tool of its own."""
import sys


def any_alphabet():
    """Print UTF-8. Piped Python on Windows uses an old code page, where one ₱ or → would stop the script."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
