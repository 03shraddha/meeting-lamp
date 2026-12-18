# meeting-lamp

A Python script that turns a Philips WiZ bulb red 2 minutes before each meeting and then restores the bulb's color.

- Code: `meeting_light.py`, one file, standard library only. Do not add a dependency.
- Commands: `discover`, `status`, `test`, `sync`, `run`. Run them as `python3 meeting_light.py <command>`.
- Keep `config.json`, `schedule.json`, `.signing_key` and `.saved_state.json` out of git. Never print or commit `ical_url`.
- Never read the calendar with an AI. The sync keeps the start time, a short title and the response only.
- The daemon accepts replies only from `bulb_ip`. Keep it that way.
- Use `config.example.json` and `schedule.example.json` as the shape of the settings.

Read [CONTRIBUTING](.github/CONTRIBUTING.md) for the setup, the commands and how the parts fit. Read [docs](docs/how-it-works.md) for the guides and the reference.
