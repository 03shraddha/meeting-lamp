# run

Run the daemon. See the [README](../../README.md) for what meeting-lamp does.

Every `tick_seconds` it syncs the calendar when `sync_minutes` have passed, loads the meetings, and turns the alert on or off. With no command, the script runs this.

Reads every key in [Settings](../settings.md).

```bash
python3 meeting_light.py run
```
