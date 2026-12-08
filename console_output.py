"""Fork modification 2026-12-08; GPL-3.0. Safe diagnostic display on legacy consoles."""
import builtins
import sys

def safe_print(*values, sep=" ", end="\n", file=None, flush=False):
    stream = sys.stdout if file is None else file
    if stream is None:
        return
    text = (" " if sep is None else sep).join(str(value) for value in values)
    ending = "\n" if end is None else end
    encoding = getattr(stream, "encoding", None)
    if encoding:
        # Only the display copy is converted; source and returned model text
        # remain Unicode. Writers used for the web stream may have no encoding.
        text = text.encode(encoding, errors="backslashreplace").decode(encoding)
        ending = ending.encode(encoding, errors="backslashreplace").decode(encoding)
    builtins.print(text, end=ending, file=stream, flush=flush)
