import os


class WorkspaceLock:
    """One worker owner per workspace, including across independent app processes."""

    def __init__(self, path):
        self.path = path
        self.stream = None

    def acquire(self):
        stream = self.path.open("a+b")
        try:
            if stream.seek(0, 2) == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            stream.close()
            raise RuntimeError("Workspace already has a worker. Open the existing instance instead.") from exc
        self.stream = stream

    def close(self):
        if self.stream:
            # Closing releases the OS lock even after process termination.
            self.stream.close()
            self.stream = None
