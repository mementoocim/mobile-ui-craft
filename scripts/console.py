"""Shared by the other scripts, not a tool of its own."""
import sys


UNNAMED = "A resource failed to load"


def any_alphabet():
    """Print UTF-8. Piped Python on Windows uses an old code page, where one ₱ or → would stop the script."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def page_faults(reports, away=()):
    """What went wrong inside the pages, line by line, and whether a tap found nothing. Takes (name, report) pairs,
    and what the pages asked for and did not get, which they cannot name themselves."""
    lines = [("  " + (f"{name}: " if name else "") + finding["detail"]) for name, report in reports
             for finding in (report or {}).get("findings", ()) if finding["kind"] == "script-error" and not (away and finding["detail"] == UNNAMED)]
    missed = any("Nothing to tap at " in line for line in lines)
    said = ["Went wrong in the page:", *dict.fromkeys(lines)] if lines else []
    return [f"Not loaded: {', '.join(away)}"] * bool(away) + said + ["The picture shows the screen without that tap."] * missed, missed


def late(page):
    """Fill the frames of a sheet once they have their size. A page that reads its width while it loads would find 0."""
    fill = ("<script>(function () { var once = function () { document.querySelectorAll('[data-page]').forEach(function (frame) {"
            " frame.srcdoc = frame.dataset.page; delete frame.dataset.page; }); };"
            " requestAnimationFrame(function () { requestAnimationFrame(once); }); setTimeout(once, 500); })();</script>")
    return page.replace(' srcdoc="', ' data-page="').replace("</body></html>", fill + "</body></html>")
