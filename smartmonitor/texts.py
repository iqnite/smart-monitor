import json


class Texts:
    def __init__(self, path: str | None = None):
        if path is None:
            path = "resources/texts.json"
        with open(path, "r", encoding="utf-8") as f:
            self.text = json.load(f)

    def format(self, key: str, *args, **kwargs) -> str:
        return self.text.get(key, "").format(*args, **kwargs)

    __call__ = format
