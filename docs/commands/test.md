# test

Turn the bulb red for 5 seconds. See the [README](../../README.md) for what meeting-lamp does.

Saves the bulb's state, sends the alert color, waits 5 seconds, then restores the state. Exits with an error when the red command fails.

Uses the `alert` setting.

```bash
python3 meeting_light.py test
```
