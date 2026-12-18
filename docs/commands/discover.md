# discover

Find bulbs on the network. See the [README](../../README.md) for what meeting-lamp does.

Sends one getPilot command to 255.255.255.255 on the bulb port and prints the address and reply of every bulb that answers within 2 seconds.

Prints `no bulb replied` and a hint when none answers. Check the Wi-Fi band and the **Allow local communication** setting in the WiZ app.

```bash
python3 meeting_light.py discover
```
