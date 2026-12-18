# Contributing to meeting-lamp

See the [README](../README.md) for what meeting-lamp does. This page holds the setup steps, the commands and how the code fits together. The [docs](../docs/how-it-works.md) hold the guides and the reference.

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

The plist writes the daemon's output to `/tmp/meetinglight.log`.

## Commands

| Command | What it does |
|---------|--------------|
| `discover` | Find bulbs on the network |
| `status` | Print the bulb's state |
| `test` | Red for 5 seconds, then restore |
| `sync` | Fill the schedule from the iCal address |
| `run` | The daemon loop, and the default with no command |

Each command has a page in [docs/commands](../docs/commands/run.md).

## How the pieces fit

The whole program is one file, `meeting_light.py`. It uses the Python standard library only.

| Part | What it does |
|------|--------------|
| Bulb functions (`udp`, `get_pilot`, `set_pilot`, `find_bulb`, `sign`) | Send JSON commands to the bulb over UDP on port 38899, find it again by MAC address when its IP changes, and sign commands for newer firmware |
| `load_meetings`, `in_alert_window` | Read `schedule.json`, keep the meetings that count, and say whether now is inside the alert window |
| Calendar functions (`parse_ics`, `ics_to_meetings`, `sync`) | Read the secret iCal address and write `schedule.json` |
| `alert_on`, `alert_off` | Save the bulb's state and turn it red, then put the state back |
| `run` | Every `tick_seconds`, sync when due, then turn the alert on or off |

The order of work in the daemon: sync the calendar when `sync_minutes` have passed, load the meetings, check the alert window, and call `alert_on` or `alert_off`. The saved bulb state lives in `.saved_state.json`, which is in `.gitignore`.

## Local files

These files hold personal data and are in `.gitignore`: `config.json`, `schedule.json`, `.signing_key` and `.saved_state.json`.

## Tests

The repository has no test suite. Run `python3 meeting_light.py test` against your bulb after a change.
