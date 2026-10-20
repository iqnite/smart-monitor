import json
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass
class UntisConnectionConfig:
    server: str
    username: str
    password: str
    school: str
    useragent: str


@dataclass
class UntisConfig:
    connection: UntisConnectionConfig
    klasse: str
    hidden_subjects: list[str]
    refresh_interval: int


@dataclass
class IVBConfig:
    url: str
    stopID: int
    colors: dict[str, str]
    refresh_interval: int


@dataclass
class Config:
    widgets: list[WidgetConfig]
    web: dict[str, WebConfig]
    untis: dict[str, UntisConfig]
    ivb: dict[str, IVBConfig]


@dataclass
class WidgetConfig:
    type: str
    name: str
    title: str


@dataclass
class WebConfig:
    url: str


def load_config(path: str | Path | None = None) -> Config:
    if path is None:
        path = os.getenv("CONFIG_PATH", "~/.config/smartmonitor/config.json")
    if isinstance(path, str):
        path = Path(path)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return Config(
            widgets=[
                WidgetConfig(
                    type=widget.get("type", ""),
                    name=widget.get("name", ""),
                    title=widget.get("title", ""),
                )
                for widget in data.get("widgets", [])
            ],
            ivb={
                ivb_id: IVBConfig(
                    url=ivb.get("url", ""),
                    stopID=ivb.get("stopID", 0),
                    colors=ivb.get("colors", {}),
                    refresh_interval=ivb.get("refresh_interval", 30),
                )
                for ivb_id, ivb in data.get("ivb", {}).items()
            },
            untis={
                untis_id: UntisConfig(
                    connection=UntisConnectionConfig(
                        server=untis.get("connection", {}).get("server", ""),
                        username=untis.get("connection", {}).get("username", ""),
                        password=untis.get("connection", {}).get("password", ""),
                        school=untis.get("connection", {}).get("school", ""),
                        useragent=untis.get("connection", {}).get("useragent", ""),
                    ),
                    hidden_subjects=untis.get("hidden_subjects", []),
                    klasse=untis.get("klasse", ""),
                    refresh_interval=untis.get("refresh_interval", 60),
                )
                for untis_id, untis in data.get("untis", {}).items()
            },
            web={
                web_id: WebConfig(
                    url=web.get("url", ""),
                )
                for web_id, web in data.get("web", {}).items()
            },
        )
