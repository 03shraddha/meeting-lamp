# sync

Fill the schedule from the iCal address. See the [README](../../README.md) for what meeting-lamp does.

Reads `ical_url`, keeps the start time, the title and your response, and writes `schedule_file`. Prints how many events it found and how many turn the bulb red.

Needs `ical_url` and `my_email`. Prints `sync did nothing` when either is missing. See [Calendar sync](../calendar-sync.md).

```bash
python3 meeting_light.py sync
```
