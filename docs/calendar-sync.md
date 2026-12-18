# Calendar sync

The README holds the setup steps. See [Calendar sync](../README.md#calendar-sync). See [How it works](how-it-works.md) for how the schedule is used. This page lists what the sync does.

## What the sync does

| Step | Detail |
|------|--------|
| Address | Must start with `https://` |
| Window | From one hour ago to `sync_days` days ahead |
| Cancelled events | Skipped |
| Moved instances of a repeat | The moved one counts, the old slot does not |
| Your response | `accepted`, `declined`, `tentative`, `needsAction`, or `none` for an event with no guests |
| Download limit | 5,000,000 bytes |
| Errors | Prints the error type only, never the address |
