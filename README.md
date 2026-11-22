# meeting-lamp

A Philips WiZ bulb turns red for the 2 minutes before each meeting. When the meeting starts, the bulb goes back to its previous color.

It runs as a small Python daemon with no dependencies. It talks to the bulb over UDP on your local network.

## How it works

1. `schedule.json` holds your next meetings. You can fill it from Google Calendar with a script or an assistant.
2. Every 15 seconds the daemon checks whether a meeting starts in the next 2 minutes.
3. If one does, it saves the bulb's current state and sets the bulb to full red.
4. When the meeting starts, it restores the saved state.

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

`schedule.json` has a list of meetings. Each meeting has a `title` and a `start` time in ISO 8601 format with a time zone.

## Newer firmware

Some newer WiZ firmware accepts only signed commands. If the bulb refuses `setPilot`, put the `udp_signing_key` from your WiZ app export into a file named `.signing_key`. This file is in `.gitignore`. Do not commit it.
