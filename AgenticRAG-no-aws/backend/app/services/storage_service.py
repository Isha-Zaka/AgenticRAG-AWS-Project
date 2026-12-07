from pathlib import Path
from uuid import uuid4

class LocalStorage:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, name, data):
        path = self.root / (uuid4().hex + Path(name).suffix.lower())
        path.write_bytes(data)
        return path

    def delete(self, key):
        path = self.root / Path(key).name
        path.unlink(missing_ok=True)
