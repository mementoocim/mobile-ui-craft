"""Shared by the other scripts, not a tool of its own."""
import sys


def any_alphabet():
    """Print UTF-8. Piped Python on Windows uses an old code page, where one ₱ or → would stop the script."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def page_faults(reports):
    """What went wrong inside the pages, line by line, and whether a tap found nothing. Takes (name, report) pairs."""
    lines = [("  " + (f"{name}: " if name else "") + finding["detail"]) for name, report in reports
             for finding in (report or {}).get("findings", ()) if finding["kind"] == "script-error"]
    missed = any("Nothing to tap at " in line for line in lines)
    said = ["Went wrong in the page:", *dict.fromkeys(lines)] if lines else []
    return said + ["The picture shows the screen without that tap."] * missed, missed
