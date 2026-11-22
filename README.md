# meeting-lamp

My lamp turns red 2 minutes before every meeting.

<p align="center"><img src="media/demo.gif" width="300" alt="The lamp turns red before a meeting"></p>

[Watch the demo with sound](media/demo.mp4)

## How it works

A small Python script reads your next meetings from `schedule.json` and checks the time every 15 seconds. Two minutes before a meeting you accepted, it saves the bulb's color and sets the bulb to red. When the meeting starts, the bulb goes back to its old color.

The script talks to a Philips WiZ bulb over UDP on your Wi-Fi. It needs no cloud account and no extra packages. You can fill `schedule.json` from Google Calendar with a script or an assistant.

## Setup

1. Connect the bulb to the same Wi-Fi network as your computer.
2. In the WiZ app, turn on **Allow local communication**.
3. Copy the example files:

   ```bash
   cp config.example.json config.json
   cp schedule.example.json schedule.json
   ```

4. Find the bulb's IP address and put it in `config.json` as `bulb_ip`:

   ```bash
   python3 meeting_light.py discover
   ```

5. Test the bulb. It turns red for 5 seconds and then goes back to its color:

   ```bash
   python3 meeting_light.py test
   ```

## Run it

```bash
python3 meeting_light.py run
```

To start it at login on macOS, copy `com.meetinglamp.plist.example` to `~/Library/LaunchAgents/com.meetinglamp.plist`. Set the script path in it, then load it:

```bash
launchctl load ~/Library/LaunchAgents/com.meetinglamp.plist
```

## Settings

`config.json`:

| Key | Default | Meaning |
|---|---|---|
| `bulb_ip` | | IP address of the bulb |
| `lead_minutes` | 2 | Minutes before a meeting that the bulb turns red |
| `alert` | full red | The color for the alert, as WiZ `setPilot` params |
| `tick_seconds` | 15 | How often the daemon checks the schedule |
| `schedule_file` | `schedule.json` | Path to the meetings file |

`schedule.json` has a list of meetings. Each meeting has a `title` and a `start` time in ISO 8601 format with a time zone. It can also have a `response` field with your Google Calendar response. The bulb turns red only when `response` is `accepted`. Meetings you declined, have not answered, or that have no other guests do not turn it red. A meeting with no `response` field counts as accepted.

## Newer firmware

Some newer WiZ firmware accepts only signed commands. If the bulb refuses `setPilot`, put the `udp_signing_key` from your WiZ app export into a file named `.signing_key`. This file is in `.gitignore`. Do not commit it.
