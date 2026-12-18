# How it works

This page says what the script does each cycle. See the [README](../README.md) for what you get.

The README holds the overview. See [How the lamp works](../README.md#how-the-lamp-works). This page adds the schedule file and what happens when the bulb moves.

## The schedule file

`schedule.json` has a list of meetings. Each meeting has a `title` and a `start` time in ISO 8601 format with a time zone. It can also have a `response` field with your Google Calendar response. The bulb turns red when `response` is `accepted`, or `none` for an event you added with no guests. Meetings you declined, marked as maybe or have not answered do not turn it red. A meeting with no `response` field counts as accepted.

## When the bulb moves

Set `bulb_mac` in `config.json`. When the router gives the bulb a new IP address, the daemon asks every address on your network for its state, keeps the one whose MAC matches, and saves the new address in `config.json`. It looks again at most once a minute.

See [Settings](settings.md) for every key.
