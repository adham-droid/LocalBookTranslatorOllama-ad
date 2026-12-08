"""Fork modification 2026-12-08; GPL-3.0. Cooperative process-level workspace lock."""
import os
from pathlib import Path

class WorkspaceBusy(RuntimeError):
    pass

class WorkspaceLock:
    def __init__(self, root):
        self.path = Path(root) / ".workspace.lock"
        self.stream = None

    def __enter__(self):
        if self.stream is not None:
            raise RuntimeError("Lock already held")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        stream = self.path.open("a+b")
        try:
            stream.seek(0, os.SEEK_END)
            if stream.tell() == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise WorkspaceBusy("Workspace is locked or locking is unavailable") from exc
        except BaseException:
            stream.close()
            raise
        self.stream = stream
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.stream is not None:
            # Closing the descriptor releases the OS lock, even on process exit.
            # Do not unlink the lock file: another process may hold its inode.
            self.stream.close()
            self.stream = None
