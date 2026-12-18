# Settings

This page lists every key in `config.json`. See [How it works](how-it-works.md) for what they change. Copy `config.example.json` to start.

`config.json`:

| Key | Default | Meaning |
|---|---|---|
| `bulb_ip` | | IP address of the bulb |
| `bulb_mac` | | MAC address of the bulb. When the router gives the bulb a new IP address, the daemon finds it by this MAC and saves the new address |
| `lead_minutes` | 2 | Minutes before a meeting that the bulb turns red |
| `alert` | full red | The color for the alert, as WiZ `setPilot` params |
| `tick_seconds` | 15 | How often the daemon checks the schedule |
| `schedule_file` | `schedule.json` | Path to the meetings file |
| `ical_url` | | Secret iCal address of your calendar |
| `my_email` | | Your email on the calendar, to find your response |
| `sync_minutes` | 15 | How often the daemon reads the calendar |
| `sync_days` | 2 | How many days ahead to read |
| `port` | 38899 | The UDP port of the bulb. Leave it unless your bulb uses another |

The default alert is `{"r": 255, "g": 0, "b": 0, "dimming": 100}`.

## Files the script reads and writes

| File | Use |
|------|-----|
| `config.json` | Your settings. In `.gitignore` |
| `schedule.json` | Your meetings. In `.gitignore` |
| `.signing_key` | The signing key for newer firmware. In `.gitignore` |
| `.saved_state.json` | The bulb's color while the alert is on. In `.gitignore` |

See [Newer firmware](firmware.md) for `.signing_key`.
