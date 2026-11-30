import json
import os

from dotenv import load_dotenv

load_dotenv()


class Texts:
    def __init__(self, path: str | None = None):
        if path is None:
            path = os.getenv("TEXTS_PATH", "resources/en.json")
        with open(path, "r", encoding="utf-8") as f:
            self.text = json.load(f)

    def format(self, key: str, *args, **kwargs) -> str:
        return self.text.get(key, "").format(*args, **kwargs)

    __call__ = format
