# DYI Smart Info Board

A simple, customizable smart info board that displays the time, date, upcoming events, transit information, and other useful information, with focus on customization and efficiency.

Note that this project is not meant as a drag-and-drop solution and requires some configuration before it can be used. If you're fine with that, read on!

## Installation

The project is mainly meant for Raspberry Pi, but it should work on any machine with Python 3.12 or higher. However, some features like deep standby mode may not work on non-Raspberry Pi devices.

To install on a Raspberry Pi, simply run the following command in your terminal:

```bash
curl -sSL https://raw.githubusercontent.com/iqnite/smart-monitor/main/scripts/install.sh | bash
```

This will install the necessary dependencies, clone the repository, and enable autostart for the application. After the installation is complete, you need to configure the application by editing the `config.json` file at ~/.config/smartmonitor/config.json. Read the configuration section below for more information.

## Updating

To update the application, simply run the following command in your terminal:

```bash
smartmonitor-update
```

## Configuration

By default, the application will look for a configuration file at `~/.config/smartmonitor/config.json`. If it doesn't exist, you can create it manually or copy the default configuration from [resources/example.config.json](resources/example.config.json) in the repository. You can also specify a different configuration file by setting the `CONFIG_PATH` environment variable in a `.env` file.

For details about data types and valid values for the configuration file, please refer to the [Configuration Schema](resources/schemas/config.json) in the repository.

### General Settings

- `change_interval`: The interval in seconds at which the application will refresh its data and switch between different widgets.
- `screen_timeout`: The time in seconds after which the screensaver will activate if there is no user interaction.
- `standby_times`: A list of time ranges during which the application will be in standby mode.
- `wakeup_times`: A list of time ranges during which the application will never go into standby or screensaver mode.

### Widgets

The application displays information through various widgets, which can be switched between by swiping left or right on the screen. The `widgets` section in the configuration file defines the order and title for each widget. A list entry has the following structure:

- `title`: The title of the widget, which will be displayed in the navigation bar.
- `type`: The type of the widget, which determines its functionality. The available widget types are listed below.
- `name`: The name of the widget, which is used to identify it in the configuration file.

### Widget Types

The following widget types can be defined in the respective configuration sections. In each section, use the `name` of the widget as the key, which is used to reference it in the `widgets` section.

You are encouraged to contribute additional widget types by submitting a pull request with the new widget implementation and its configuration schema!

#### Web Widget

The web widget displays a web page in a full-screen view. It requires a URL to be specified in the configuration's `url` field.

#### Agenda Widget

The agenda widget displays upcoming events and tasks from Google Calendar and Google Tasks. It requires a Google API project with the Calendar and Tasks APIs enabled, as well as OAuth 2.0 credentials.

This documentation assumes that you have already set up a Google API project and obtained the necessary credentials. If you haven't done so, please refer to the [Google API documentation](https://developers.google.com/calendar/quickstart/python) for instructions on how to create a project and obtain OAuth 2.0 credentials. Place the credentials file in a secure location on your device.

Each agenda widget accepts the following configuration options:

- `credentials_path`: The path to the Google API credentials file (JSON format) that you obtained from the Google API Console.
- `token_path`: The path to the token file (JSON format) that will be created after the first successful authentication. This file stores the access and refresh tokens for the Google API.
- `max_items`: The maximum number of items to display in the agenda.
- `refresh_interval`: The interval in seconds at which the agenda will be refreshed.

Upon the first run, the application will prompt you to authenticate with your Google account. Follow the instructions in the browser to complete the authentication process. After successful authentication, the application will be able to access your Google Calendar and Tasks data.

All data is stored locally in the specified `token_path` file, and no data is sent to any external servers. The application only accesses your Google Calendar and Tasks data through the Google API.

#### IVB Public Transport Widget

The IVB public transport widget displays real-time departure information from a specific public transport station. Data is fetched from the API of the Innsbrucker Verkehrsbetriebe (IVB).

Each IVB widget has the following configuration options:

- `url`: The URL of the IVB API endpoint for the specific station. Usually, this is `https://smartinfo.ivb.at/api/JSON/PASSAGE`.
- `stopID`: The ID of the public transport station for which you want to display departure information. [Where do I find the station ID?](#getting-the-ivb-stop-id)
- `colors`: A dictionary that defines the colors for different routes. The keys are the route names, and the values are the corresponding colors in hexadecimal format (e.g., `"#FF0000"` for red).
- `refresh_interval`: The interval in seconds at which the departure information will be refreshed.

#### Untis Timetable Widget

The Untis timetable widget displays the timetable for a specific class from the Untis system. It requires an Untis account and access to the school's timetable data.

Each Untis widget accepts the following configuration options:

- `connection`: A dictionary containing the connection details for the Untis server. It includes the following keys:
  - `server`: The URL of the Untis server. Usually, this is the same as the school's WebUntis URL, in the format `<school>.webuntis.com`.
  - `school`: The school ID. Usually, this is the same as the first part of the school's WebUntis URL, before the `.webuntis.com` part.
  - `username`: The username for the Untis account.
  - `password`: The password for the Untis account.
  - `useragent`: The user agent string to be used when making requests to the Untis server. This is used to identify the application making the request. If unsure, use a descriptive string like `SmartMonitor/1.0`.
- `klasse`: The class for which you want to display the timetable, like `1a`.
- `hidden_subjects`: A list of subjects that should be hidden in the timetable. If a subject is in this list, it will not be displayed in the timetable.
- `end_of_day`: The time of day (in 24-hour format) after which the timetable will start displaying the next day's schedule. For example, if set to `15:00`, the timetable will show the next day's schedule after 3 PM.
- `refresh_interval`: The interval in seconds at which the timetable will be refreshed.

### Temperature in the Header

To display the current temperature in the header, set `weather._header.location` in the configuration file to a dictionary with the latitude and longitude of the desired location. The application will then fetch the current temperature from the Open-Meteo API and display it in the header instead of the current widget's title.

## Localization

To use the application in a different language, you can copy the [resources/en.json](resources/en.json) file to a new file with the desired language code (e.g., `de.json` for German) and translate the strings in that file. Then, set the `TEXTS_PATH` environment variable in the `.env` file to point to the new translation file. The application will then use the translated strings for all text displayed in the UI.

You are encouraged to contribute translations for other languages by submitting a pull request with the translated JSON file!

## Power Modes

The application supports different power modes to save energy when the device is not in use.

In screensaver mode, the application will display a screensaver with the current time, date, and the next upcoming event. The screensaver will activate after the specified `screen_timeout` period of inactivity. During screensaver mode, the application will not synchronize new data and rely on the last fetched data. The screensaver can be exited by touching the screen. During `wakeup_times`, the screensaver will not activate.

In standby mode, the application will turn off the display and stop all data synchronization. The device will enter standby mode during the specified `standby_times` periods. On some displays, touch detection may not work in standby mode, so the application will not be able to detect user interaction. The device will exit standby mode during the specified `wakeup_times` periods or at the end of the `standby_times` periods.

## Getting the IVB Stop ID

1. Go to the [IVB SmartInfo website](https://smartinfo.ivb.at)
2. Open the developer tools in your browser (usually by pressing F12 or right-clicking and selecting "Inspect").
3. Go to the "Network" tab in the developer tools.
4. Click the menu button in the top-right corner of the IVB SmartInfo and enter the desired station in the search bar.
5. Select the station from the search results. The page will load the departure information for that station.
6. In the "Network" tab, look for a request to the API endpoint (usually `https://smartinfo.ivb.at/api/JSON/PASSAGE`) and click on it. If there are multiple requests, select the last one.
7. In the request details, look for the `stopID` parameter in the request URL or in the request payload. The value of this parameter (e.g., `68308`) is the ID of the station you selected.
