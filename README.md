<h1 align="center">💡 meeting-lamp</h1>

<p align="center"><b>My lamp turns red 2 minutes before every meeting.</b></p>

<p align="center"><a href="https://github.com/03shraddha/meeting-lamp"><img alt="GitHub stars" src="https://img.shields.io/github/stars/03shraddha/meeting-lamp?logo=github&label=stars"></a> <a href="https://www.apple.com/macos/"><img alt="runs on macOS" src="https://img.shields.io/badge/runs_on-macOS-1e1b4b?logo=apple&logoColor=white"></a> <a href="https://www.wizconnected.com"><img alt="works with Philips WiZ" src="https://img.shields.io/badge/works_with-Philips_WiZ-1e1b4b"></a></p>

Made by [@03shraddha](https://github.com/03shraddha)

## Features

meeting-lamp turns a Philips WiZ bulb red before your meetings and puts its color back after. Clone the repository to use it; the steps are in [CONTRIBUTING](.github/CONTRIBUTING.md).

<p align="center">🔴<br><b>Red before you join</b><br>Two minutes before a meeting you accepted, or an event you added yourself, the bulb turns red.</p>

<p align="center">🎨<br><b>Back to your color</b><br>When the meeting starts, the bulb goes back to its old color.</p>

<p align="center">✅<br><b>Only your meetings</b><br>Meetings you declined, marked as maybe or have not answered do not turn it red.</p>

<p align="center">🔒<br><b>Your calendar stays private</b><br>It drops descriptions, links and guest lists. No AI reads your calendar.</p>

<p align="center">🧰<br><b>No sign-up needed</b><br>It needs no cloud account and no extra packages.</p>

## In action

<p align="center"><img src="media/demo.gif" width="300" alt="The lamp turns red before a meeting"></p>

<p align="center"><b><a href="media/demo.mp4">Watch the demo with sound</a></b></p>

## How the lamp works

A small Python script reads your next meetings from `schedule.json` and checks the time every 15 seconds. Two minutes before a meeting you accepted, or an event you added yourself, it saves the bulb's color and sets the bulb to red. When the meeting starts, the bulb goes back to its old color.

The script talks to a Philips WiZ bulb over UDP on your Wi-Fi. It needs no cloud account and no extra packages. It can fill `schedule.json` from your Google Calendar by itself. See [Calendar sync](#calendar-sync).

## Calendar sync

The daemon can read your calendar from its secret iCal address every 15 minutes. It keeps only the start time, the title and your response for each event. It drops descriptions, links and guest lists. No AI reads your calendar.

1. In Google Calendar, open **Settings**, then your calendar, then **Integrate calendar**.
2. Copy **Secret address in iCal format**. Some work accounts hide this option. Then you must fill `schedule.json` another way.
3. In `config.json`, set `ical_url` to that address and `my_email` to your calendar email.
4. Test it with `python3 meeting_light.py sync`.

Anyone with the secret address can read your calendar. Keep it only in `config.json`, which is in `.gitignore`. If it leaks, reset it in the same settings page.

The sync supports one-off events and events that repeat daily or weekly. It skips monthly and yearly repeats.

Do not let an AI assistant fill `schedule.json` from your calendar. Anyone can send you an invite, and its description can hold instructions to the assistant.

## Fit

- Use it when you own a Philips WiZ bulb and want a light that warns you before a meeting.
- Look elsewhere when your bulb is not a WiZ bulb: the script talks only to WiZ bulbs.
- Look elsewhere when your work account hides the secret iCal address: then you must fill the schedule file another way.

The bulb and your computer must share one Wi-Fi network, and the WiZ app must allow local communication, or the script cannot reach the bulb.

Clone the repository, turn on local communication in the WiZ app, and follow the setup steps in [CONTRIBUTING](.github/CONTRIBUTING.md).

## How it compares

| | [03shraddha/meeting-lamp](https://github.com/03shraddha/meeting-lamp) | [theak/eventstarts](https://github.com/theak/eventstarts) | [ZacSadan/InMeeting-Light](https://github.com/ZacSadan/InMeeting-Light) |
|---|---|---|---|
| Output | WiZ | Webhook | Yeelight |
| Calendar | iCal | iCal | Google API |
| Runs as | Daemon | Script | Cron |
| Extra packages | None | pip | pip |

## Security

- The bulb accepts commands from any device on your Wi-Fi. This is how WiZ local control works. Put guests on a separate network.
- The daemon accepts replies only from `bulb_ip`. Another device cannot answer in the bulb's place.
- The daemon opens no listening port and runs no code from the bulb or the calendar.
- The daemon sets `.signing_key` to owner-only access when it reads the key.

The script does not do these:

- ❌ sends your calendar to an AI
- ❌ keeps descriptions, links or guest lists
- ❌ opens a listening port
- ❌ runs code from the bulb or the calendar
- ❌ accepts a reply from any address but the bulb's
- ❌ sends telemetry
- ❌ updates itself
