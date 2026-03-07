import os


class FilesystemGateway:
    """Safe helper in read-only pattern for this skeleton."""

    def __init__(self, base_path: str, logger):
        self.base_path = base_path
        self.logger = logger

    def read_text(self, rel_path: str):
        full = os.path.join(self.base_path, rel_path)
        with open(full, "r", encoding="utf-8") as f:
            return f.read()

    def write_text(self, *_args, **_kwargs):
        self.logger.warning("Blocked filesystem write attempt")
        return {"status": "blocked", "message": "Filesystem writes disabled in stub mode."}
