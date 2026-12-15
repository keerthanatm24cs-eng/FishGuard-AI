"""Storage abstraction. LocalStorage is for development; implement Storage for S3/GCS later and return it from get_storage()."""
import os, re, pathlib
class Storage:
    def save(self, name: str, data: bytes) -> None: raise NotImplementedError
    def read(self, name: str) -> bytes: raise NotImplementedError
    def delete(self, name: str) -> None: raise NotImplementedError
class LocalStorage(Storage):
    NAME = re.compile(r"^[0-9a-f]{32}\.(pdf|png|jpg)$")   # server-generated names only
    def __init__(self, root):
        self.root = pathlib.Path(root).resolve(); self.root.mkdir(parents=True, exist_ok=True)
    def _path(self, name):
        if not self.NAME.fullmatch(name): raise ValueError("invalid stored filename")
        p = (self.root / name).resolve()
        if p.parent != self.root: raise ValueError("path traversal blocked")
        return p
    def save(self, name, data):
        with open(self._path(name), "xb") as f: f.write(data)
    def read(self, name): return self._path(name).read_bytes()
    def delete(self, name): self._path(name).unlink(missing_ok=True)
def get_storage() -> Storage:   # read per request so config changes and tests apply; keep outside any static dir
    return LocalStorage(os.getenv("FG_UPLOAD_DIR", "./data/uploads"))
