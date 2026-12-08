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
    end_of_day: str


@dataclass
class GoogleConfig:
    credentials_path: str
    token_path: str
    max_items: int
    refresh_interval: int


@dataclass
class IVBConfig:
    url: str
    stopID: int
    colors: dict[str, str]
    refresh_interval: int


@dataclass
class GeneralConfig:
    change_interval: int
    screen_timeout: int
    screen_control_port: str
    wakeup_times: list[str]
    standby_times: list[str]


@dataclass
class WeatherConfig:
    location: dict[float, float]
    refresh_interval: int


@dataclass
class WidgetConfig:
    type: str
    name: str
    title: str
    display_at: list[str]


@dataclass
class WebConfig:
    url: str


@dataclass
class Config:
    widgets: list[WidgetConfig]
    general: GeneralConfig
    web: dict[str, WebConfig]
    untis: dict[str, UntisConfig]
    ivb: dict[str, IVBConfig]
    google: dict[str, GoogleConfig]
    weather: dict[str, WeatherConfig]


def load_config(path: str | Path | None = None) -> Config:
    if path is None:
        path = os.getenv("CONFIG_PATH", "~/.config/smartmonitor/config.json")
    if isinstance(path, str):
        path = Path(path)
    path = path.expanduser()
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return Config(
            widgets=[
                WidgetConfig(
                    type=widget.get("type", ""),
                    name=widget.get("name", ""),
                    title=widget.get("title", ""),
                    display_at=widget.get("display_at", []),
                )
                for widget in data.get("widgets", [])
            ],
            general=GeneralConfig(
                change_interval=data.get("general", {}).get("change_interval", 0),
                screen_timeout=data.get("general", {}).get("screen_timeout", 60),
                screen_control_port=data.get("general", {}).get(
                    "screen_control_port", "HDMI-A-1"
                ),
                wakeup_times=data.get("general", {}).get("wakeup_times", []),
                standby_times=data.get("general", {}).get("standby_times", []),
            ),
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
                    end_of_day=untis.get("end_of_day", "17:00"),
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
            google={
                google_id: GoogleConfig(
                    credentials_path=google.get(
                        "credentials_path", "temp/credentials.json"
                    ),
                    token_path=google.get("token_path", "temp/token.json"),
                    max_items=google.get("max_items", 8),
                    refresh_interval=google.get("refresh_interval", 300),
                )
                for google_id, google in data.get("google", {}).items()
            },
            weather={
                weather_id: WeatherConfig(
                    location=weather.get("location", ""),
                    refresh_interval=weather.get("refresh_interval", 300),
                )
                for weather_id, weather in data.get("weather", {}).items()
            },
        )
