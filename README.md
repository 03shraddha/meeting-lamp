# meeting-lamp

<table align="right"><tr><td><img width="180" src="media/demo.gif" alt="The lamp turns red before a meeting"></td></tr></table>

Made by [@03shraddha](https://github.com/03shraddha)

My lamp turns red 2 minutes before every meeting.

[Watch the demo with sound](media/demo.mp4)

## How it works

A small Python script reads your next meetings from `schedule.json` and checks the time every 15 seconds. Two minutes before a meeting you accepted, or an event you added yourself, it saves the bulb's color and sets the bulb to red. When the meeting starts, the bulb goes back to its old color.

The script talks to a Philips WiZ bulb over UDP on your Wi-Fi. It needs no cloud account and no extra packages. It can fill `schedule.json` from your Google Calendar by itself. See [Calendar sync](#calendar-sync).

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
| `bulb_mac` | | MAC address of the bulb. When the router gives the bulb a new IP address, the daemon finds it by this MAC and saves the new address |
| `lead_minutes` | 2 | Minutes before a meeting that the bulb turns red |
| `alert` | full red | The color for the alert, as WiZ `setPilot` params |
| `tick_seconds` | 15 | How often the daemon checks the schedule |
| `schedule_file` | `schedule.json` | Path to the meetings file |
| `ical_url` | | Secret iCal address of your calendar |
| `my_email` | | Your email on the calendar, to find your response |
| `sync_minutes` | 15 | How often the daemon reads the calendar |
| `sync_days` | 2 | How many days ahead to read |

`schedule.json` has a list of meetings. Each meeting has a `title` and a `start` time in ISO 8601 format with a time zone. It can also have a `response` field with your Google Calendar response. The bulb turns red when `response` is `accepted`, or `none` for an event you added with no guests. Meetings you declined, marked as maybe or have not answered do not turn it red. A meeting with no `response` field counts as accepted.

## Calendar sync

The daemon can read your calendar from its secret iCal address every 15 minutes. It keeps only the start time, the title and your response for each event. It drops descriptions, links and guest lists. No AI reads your calendar.

1. In Google Calendar, open **Settings**, then your calendar, then **Integrate calendar**.
2. Copy **Secret address in iCal format**. Some work accounts hide this option. Then you must fill `schedule.json` another way.
3. In `config.json`, set `ical_url` to that address and `my_email` to your calendar email.
4. Test it:

   ```bash
   python3 meeting_light.py sync
   ```

Anyone with the secret address can read your calendar. Keep it only in `config.json`, which is in `.gitignore`. If it leaks, reset it in the same settings page.

The sync supports one-off events and events that repeat daily or weekly. It skips monthly and yearly repeats.

Do not let an AI assistant fill `schedule.json` from your calendar. Anyone can send you an invite, and its description can hold instructions to the assistant.

## Security

- The bulb accepts commands from any device on your Wi-Fi. This is how WiZ local control works. Put guests on a separate network.
- The daemon accepts replies only from `bulb_ip`. Another device cannot answer in the bulb's place.
- The daemon opens no listening port and runs no code from the bulb or the calendar.
- The daemon sets `.signing_key` to owner-only access when it reads the key.

## Newer firmware

Some newer WiZ firmware accepts only signed commands. If the bulb refuses `setPilot`, put the `udp_signing_key` from your WiZ app export into a file named `.signing_key`. This file is in `.gitignore`. Do not commit it.
