# Newer firmware

This page covers bulbs that refuse commands. See [Settings](settings.md) for the other files.

Some newer WiZ firmware accepts only signed commands. If the bulb refuses `setPilot`, put the `udp_signing_key` from your WiZ app export into a file named `.signing_key`. This file is in `.gitignore`. Do not commit it.

The script signs each command with HMAC-SHA256 when `.signing_key` exists. It sets the file to owner-only access when it reads the key.
