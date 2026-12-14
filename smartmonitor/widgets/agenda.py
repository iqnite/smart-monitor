from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, List

from google.auth.exceptions import RefreshError
from google.auth.external_account_authorized_user import Credentials
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from PySide6 import QtWidgets
from PySide6.QtCore import QTimer, Slot

from smartmonitor.config import GoogleConfig
from smartmonitor.widgets.base import BaseWidget
from smartmonitor.widgets.list_item import ListItemWidget

if TYPE_CHECKING:
    from smartmonitor.main import SmartMonitorWindow

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/tasks.readonly",
]


@dataclass
class AgendaItem:
    title: str
    dt: datetime
    display_time: str
    badge_text: str
    is_all_day: bool = False
    notes: str = ""
    color: str = ""


class GoogleCalendarWidget(BaseWidget):
    def __init__(self, parent, main_window: "SmartMonitorWindow", config: GoogleConfig):
        super().__init__(parent)
        self.main_window = main_window
        self.config = config
        self.timer = QTimer(self, interval=config.refresh_interval * 1000)
        self.timer.timeout.connect(self.update_agenda)

        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.status_label = QtWidgets.QLabel("Loading calendar & tasks...", self)
        self.status_label.setWordWrap(True)
        self.widget_layout.addWidget(self.status_label)
        self.item_widgets: List[ListItemWidget | QtWidgets.QLabel] = []

    def on_show(self):
        self.update_agenda()
        self.timer.start()

    def on_hide(self):
        self.timer.stop()
        self.cancel_worker()

    def _get_credentials(self) -> "Credentials":
        creds = None
        token_file = Path(self.config.token_path)

        if token_file.exists():
            creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except RefreshError as error:
                    error_data = error.args[1] if len(error.args) > 1 else None
                    if (
                        not isinstance(error_data, dict)
                        or error_data.get("error") != "invalid_grant"
                    ):
                        raise
                    token_file.unlink(missing_ok=True)
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.config.credentials_path, SCOPES
                    )
                    creds = flow.run_local_server(
                        port=0, access_type="offline", prompt="consent"
                    )
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.config.credentials_path, SCOPES
                )
                creds = flow.run_local_server(
                    port=0, access_type="offline", prompt="consent"
                )
            token_file.write_text(creds.to_json(), encoding="utf-8")
        if not creds or not creds.valid:
            raise Exception("Failed to obtain valid Google credentials.")
        return creds  # pyright: ignore[reportReturnType]

    def update_agenda(self):
        self.start_worker(
            self.fetch_agenda,
            self.update_display,
            self.handle_error,
        )

    def fetch_agenda(self) -> List[AgendaItem]:
        creds = self._get_credentials()
        now_utc = datetime.now(timezone.utc).isoformat()
        local_tz = datetime.now().astimezone().tzinfo
        items: List[AgendaItem] = []
        self.main_window.agenda_events.clear()

        cal_service = build("calendar", "v3", credentials=creds, cache_discovery=False)
        calendar_list_res = cal_service.calendarList().list().execute()
        calendars = calendar_list_res.get("items", [])
        for cal in calendars:
            if not cal.get("selected", True):
                continue
            cal_id = cal["id"]
            cal_summary = cal.get("summary", "")
            try:
                events_result = (
                    cal_service.events()
                    .list(
                        calendarId=cal_id,
                        timeMin=now_utc,
                        maxResults=self.config.max_items,
                        singleEvents=True,
                        orderBy="startTime",
                    )
                    .execute()
                )
            except Exception:
                continue
            for event in events_result.get("items", []):
                start_data = event.get("start", {})
                end_data = event.get("end", {})
                if "dateTime" in start_data:
                    dt = datetime.fromisoformat(start_data["dateTime"]).astimezone(
                        local_tz
                    )
                    display_time = dt.strftime(
                        self.main_window.texts("agenda_time_format")
                    )
                    if "dateTime" in end_data:
                        edt = datetime.fromisoformat(end_data["dateTime"]).astimezone(
                            local_tz
                        )
                        display_time += " - " + edt.strftime(
                            self.main_window.texts("agenda_time_format")
                        )
                    is_all_day = False
                elif "date" in start_data:
                    dt = datetime.fromisoformat(start_data["date"]).replace(
                        tzinfo=local_tz
                    )
                    display_time = dt.strftime(
                        self.main_window.texts("agenda_all_day_format")
                    )
                    is_all_day = True
                else:
                    continue
                if dt < datetime.now(local_tz):
                    continue
                agenda_item = AgendaItem(
                    title=event.get(
                        "summary", self.main_window.texts("agenda_no_title")
                    ),
                    dt=dt,
                    display_time=display_time,
                    badge_text=cal.get("summary", "E")[:3].upper(),
                    is_all_day=is_all_day,
                    notes=event.get("location") or cal_summary,
                    color=cal.get("backgroundColor"),
                )
                items.append(agenda_item)
                self.main_window.agenda_events.append(agenda_item)

        try:
            tasks_service = build(
                "tasks", "v1", credentials=creds, cache_discovery=False
            )
            tasklists = tasks_service.tasklists().list(maxResults=10).execute()

            for tasklist in tasklists.get("items", []):
                try:
                    tasks_result = (
                        tasks_service.tasks()
                        .list(
                            tasklist=tasklist["id"],
                            showCompleted=False,
                            maxResults=self.config.max_items,
                        )
                        .execute()
                    )
                except Exception:
                    continue
                for task in tasks_result.get("items", []):
                    due_str = task.get("due")
                    if due_str:
                        dt = datetime.fromisoformat(
                            due_str.replace("Z", "+00:00")
                        ).astimezone(local_tz)
                        display_time = self.main_window.texts("agenda_due").format(
                            time=dt.strftime(
                                self.main_window.texts("agenda_time_format")
                            )
                        )
                    else:
                        # Place tasks without a due date at the end of today
                        dt = datetime.now(local_tz).replace(hour=23, minute=59)
                        display_time = self.main_window.texts("agenda_todo")

                    items.append(
                        AgendaItem(
                            title=task.get(
                                "title", self.main_window.texts("agenda_no_title")
                            ),
                            dt=dt,
                            display_time=display_time,
                            badge_text="T",
                            notes=task.get("notes", ""),
                            color=tasklist.get("backgroundColor", ""),
                        )
                    )
        except Exception:
            pass

        items.sort(key=lambda x: x.dt)
        self.main_window.agenda_events.sort(key=lambda x: x.dt)
        self.main_window.agenda_events.sort(key=lambda x: (x.dt.date(), x.is_all_day))
        return items[: self.config.max_items]

    @Slot(list)
    def update_display(self, items: List[AgendaItem]):
        for old_widget in self.item_widgets:
            self.widget_layout.removeWidget(old_widget)
            old_widget.deleteLater()
        self.item_widgets.clear()

        if not items:
            self.status_label.setVisible(True)
            self.status_label.setText(self.main_window.texts("agenda_no_upcoming"))
            return

        self.status_label.setVisible(False)
        last_event_date = None
        for item in items:
            widget = ListItemWidget(
                self,
                item.title,
                item.display_time,
                title_item_index=0,
                badge_text=item.badge_text,
                color=item.color or None,
            )
            if last_event_date is None or item.dt.date() != last_event_date:
                last_event_date = item.dt.date()
                if datetime.now().date() == last_event_date:
                    header_text = self.main_window.texts("agenda_today")
                elif datetime.now().date() + timedelta(days=1) == last_event_date:
                    header_text = self.main_window.texts("agenda_tomorrow")
                else:
                    header_text = item.dt.strftime(
                        self.main_window.texts("agenda_day_header")
                    )
                date_header = QtWidgets.QLabel(header_text, self)
                date_header.setObjectName("agendaDayHeader")
                self.item_widgets.append(date_header)
                self.widget_layout.addWidget(date_header)
            self.item_widgets.append(widget)
            self.widget_layout.addWidget(widget)

    @Slot(str)
    def handle_error(self, error_message: str):
        self.status_label.setVisible(True)
        self.status_label.setText(f"Google API Error: {error_message}")
