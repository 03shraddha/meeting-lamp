#!/usr/bin/env python3
"""Turn a WiZ bulb red for the 2 minutes before each meeting, then restore it.

Reads meetings from schedule.json. With "ical_url" and "my_email" in config.json,
the daemon fills schedule.json itself from the calendar's secret iCal address.
Meetings you accepted and events you added with no guests ("response": "none")
trigger the light. Entries with no response field count too.
Talks to the bulb with raw UDP JSON on port 38899. No dependencies.

Usage:
  python3 meeting_light.py discover        # find bulbs on the LAN
  python3 meeting_light.py status          # print bulb state
  python3 meeting_light.py test            # red for 5s, then restore
  python3 meeting_light.py sync            # fill schedule.json from the iCal URL
  python3 meeting_light.py run             # the daemon loop
"""
import json, socket, sys, time, datetime as dt
from pathlib import Path

HERE = Path(__file__).parent
CFG = json.loads((HERE / "config.json").read_text()) if (HERE / "config.json").exists() else {}
BULB_IP = CFG.get("bulb_ip", "")
BULB_MAC = CFG.get("bulb_mac", "").lower().replace(":", "")
PORT = CFG.get("port", 38899)
LEAD_MIN = CFG.get("lead_minutes", 2)
ALERT = CFG.get("alert", {"r": 255, "g": 0, "b": 0, "dimming": 100})
TICK = CFG.get("tick_seconds", 15)
SCHEDULE = HERE / CFG.get("schedule_file", "schedule.json")
STATE = HERE / ".saved_state.json"
ICAL_URL = CFG.get("ical_url", "")          # secret: never print or commit it
MY_EMAIL = CFG.get("my_email", "").lower()
SYNC_MIN = CFG.get("sync_minutes", 15)
SYNC_DAYS = CFG.get("sync_days", 2)
RESTORE_KEYS = ("state", "dimming", "temp", "r", "g", "b", "c", "w", "sceneId")


def udp(msg, ip=None, tries=3, timeout=1.5):
    """Send one JSON command and return the bulb's reply.
    Replies from any other address are ignored, so another device on the
    network cannot answer in the bulb's place."""
    ip = socket.gethostbyname(ip or BULB_IP)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for _ in range(tries):
            try:
                s.sendto(json.dumps(msg).encode(), (ip, PORT))
            except OSError as e:              # e.g. macOS Local Network permission missing
                print(f"cannot reach bulb: {e.strerror}")
                return None
            deadline = time.monotonic() + timeout
            while (left := deadline - time.monotonic()) > 0:
                s.settimeout(left)
                try:
                    data, addr = s.recvfrom(4096)
                except socket.timeout:
                    break
                if addr[0] != ip:
                    continue
                try:
                    reply = json.loads(data)
                except ValueError:
                    continue
                if isinstance(reply, dict):
                    return reply
    finally:
        s.close()
    return None


def local_prefix():
    """First three octets of this computer's LAN address, e.g. '192.168.1.'."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))           # no packet is sent
        return s.getsockname()[0].rsplit(".", 1)[0] + "."
    finally:
        s.close()


_last_find = 0.0


def find_bulb():
    """The router can give the bulb a new IP address. Ask every address on
    the LAN for its state and keep the one whose MAC matches bulb_mac.
    Save the new address in config.json. Return True when found."""
    global BULB_IP, _last_find
    if not BULB_MAC or time.monotonic() - _last_find < 60:
        return False
    _last_find = time.monotonic()
    prefix = local_prefix()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        msg = json.dumps({"method": "getPilot", "params": {}}).encode()
        for _ in range(3):                    # the first round can be lost to ARP lookups
            for i in range(1, 255):
                try:
                    s.sendto(msg, (f"{prefix}{i}", PORT))
                except OSError:
                    pass
            deadline = time.monotonic() + 2
            while (left := deadline - time.monotonic()) > 0:
                s.settimeout(left)
                try:
                    data, addr = s.recvfrom(4096)
                    mac = json.loads(data).get("result", {}).get("mac", "")
                except socket.timeout:
                    break
                except (ValueError, AttributeError):
                    continue
                if mac.lower() != BULB_MAC:
                    continue
                if addr[0] != BULB_IP:
                    print(f"bulb moved from {BULB_IP} to {addr[0]}")
                    BULB_IP = addr[0]
                    cfg = json.loads((HERE / "config.json").read_text())
                    cfg["bulb_ip"] = BULB_IP
                    (HERE / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
                return True
    finally:
        s.close()
    print("bulb not found on the LAN")
    return False


def get_pilot():
    r = udp({"method": "getPilot", "params": {}})
    if r is None and find_bulb():
        r = udp({"method": "getPilot", "params": {}})
    return (r or {}).get("result")


KEY_FILE = HERE / ".signing_key"            # udp_signing_key from the WiZ app export


def sign(msg):
    """Newer WiZ firmware ("env":"pro") only accepts signed writes.
    Add sigTs to params and an HMAC-SHA256 of the compact params JSON."""
    if not KEY_FILE.exists():
        return msg
    import base64, hashlib, hmac, os
    if KEY_FILE.stat().st_mode & 0o077:       # readable by other users
        os.chmod(KEY_FILE, 0o600)
    key =bytes.fromhex(KEY_FILE.read_text().strip())
    params = {**msg.get("params", {}), "sigTs": int(time.time())}
    body = json.dumps(params, separators=(",", ":")).encode()
    mac = base64.b64encode(hmac.new(key, body, hashlib.sha256).digest()).decode()
    return {"method": msg["method"], "env": "pro", "params": params, "hmac": mac}


def set_pilot(params):
    """Return the reply on success, None on timeout or a bulb error."""
    r = udp(sign({"method": "setPilot", "params": params}))
    if r is None and find_bulb():
        r = udp(sign({"method": "setPilot", "params": params}))
    if r and "error" in r:
        err = r["error"]
        print(f"bulb refused setPilot: {err.get('code')} {err.get('message')}")
        if err.get("code") == -32602:
            print("  This firmware wants signed commands. In the WiZ app, allow all"
                  " controls, or put the udp_signing_key in .signing_key")
        return None
    return r


def build_restore(p):
    """Turn a getPilot result into setPilot params that recreate the look."""
    if not p.get("state"):
        return {"state": False}
    out = {"state": True}
    if p.get("sceneId"):                      # a WiZ scene (e.g. Warm white scene)
        out["sceneId"] = p["sceneId"]
    elif "temp" in p:                         # white mode
        out["temp"] = p["temp"]
    elif "r" in p:                            # colour mode
        out.update({k: p[k] for k in ("r", "g", "b") if k in p})
        out.update({k: p[k] for k in ("c", "w") if k in p})
    if "dimming" in p:
        out["dimming"] = p["dimming"]
    return out


def load_meetings():
    try:
        data = json.loads(SCHEDULE.read_text())
    except Exception:
        return []
    out = []
    for m in data.get("meetings", []):
        # Meetings you accepted, and events you added with no guests
        # ("none"). Declined, tentative and unanswered invites are skipped.
        # A meeting with no "response" field counts, so hand-written
        # entries still work.
        if m.get("response", "accepted") not in ("accepted", "none"):
            continue
        try:
            out.append((dt.datetime.fromisoformat(m["start"]), m.get("title", "")))
        except Exception:
            pass
    return sorted(out)


def in_alert_window(now, meetings):
    for start, title in meetings:
        if start - dt.timedelta(minutes=LEAD_MIN) <= now < start:
            return title
    return None


# ---- calendar sync: secret iCal URL -> schedule.json -----------------------
# Plain parsing, no AI in the loop. Only the start time, a short title and your
# response are kept. Descriptions, links and guest lists are dropped.

WEEKDAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
PARTSTAT = {"ACCEPTED": "accepted", "DECLINED": "declined", "TENTATIVE": "tentative"}


def _unfold(text):
    lines = []
    for line in text.splitlines():
        if line[:1] in (" ", "\t") and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)
    return lines


def _split(s, sep):
    """Split on sep, but not inside double quotes."""
    parts, cur, quoted = [], "", False
    for ch in s:
        if ch == '"':
            quoted = not quoted
        if ch == sep and not quoted:
            parts.append(cur); cur = ""
        else:
            cur += ch
    return parts + [cur]


def _prop(line):
    """'NAME;K=V;K2=V2:value' -> (NAME, {K: V}, value)"""
    quoted = False
    for i, ch in enumerate(line):
        if ch == '"':
            quoted = not quoted
        elif ch == ":" and not quoted:
            break
    else:
        return None
    bits = _split(line[:i], ";")
    params = {}
    for b in bits[1:]:
        k, _, v = b.partition("=")
        params[k.upper()] = v.strip('"')
    return bits[0].upper(), params, line[i + 1:]


def _dt(value, params):
    """iCal date-time -> aware datetime. All-day dates return None."""
    from zoneinfo import ZoneInfo
    value = value.strip()
    if params.get("VALUE") == "DATE" or len(value) == 8:
        return None
    if value.endswith("Z"):
        return dt.datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc)
    naive = dt.datetime.strptime(value, "%Y%m%dT%H%M%S")
    try:
        return naive.replace(tzinfo=ZoneInfo(params["TZID"]))
    except Exception:
        return naive.astimezone()


def parse_ics(text):
    events, ev, depth = [], None, 0
    for line in _unfold(text):
        if line.startswith("BEGIN:"):
            if line == "BEGIN:VEVENT":
                ev, depth = {"attendees": [], "exdates": set()}, 0
            elif ev is not None:
                depth += 1                    # VALARM etc. inside the event
            continue
        if line.startswith("END:"):
            if line == "END:VEVENT" and ev is not None:
                events.append(ev); ev = None
            elif ev is not None:
                depth -= 1
            continue
        if ev is None or depth:
            continue
        p = _prop(line)
        if not p:
            continue
        name, params, value = p
        try:
            if name == "DTSTART":
                ev["start"] = _dt(value, params)
            elif name == "SUMMARY":
                ev["title"] = value.replace("\\,", ",").replace("\\;", ";").replace("\\n", " ")[:80]
            elif name == "UID":
                ev["uid"] = value
            elif name == "STATUS":
                ev["status"] = value.upper()
            elif name == "RRULE":
                ev["rrule"] = dict(kv.split("=", 1) for kv in value.split(";") if "=" in kv)
            elif name == "EXDATE":
                ev["exdates"].update(_dt(v, params) for v in value.split(","))
            elif name == "RECURRENCE-ID":
                ev["recurrence_id"] = _dt(value, params)
            elif name == "ATTENDEE":
                email = value.lower().removeprefix("mailto:")
                ev["attendees"].append((email, params.get("PARTSTAT", "NEEDS-ACTION").upper()))
        except ValueError:
            pass                              # skip a bad field, keep the event
    return events


def _occurrences(ev, hi):
    """Start times of an event up to hi. Supports DAILY and WEEKLY rules."""
    start = ev.get("start")
    if start is None:
        return []
    rr = ev.get("rrule")
    if not rr:
        return [start]
    freq, step = rr.get("FREQ"), int(rr.get("INTERVAL", 1))
    if freq not in ("DAILY", "WEEKLY"):
        print(f"sync: skipped a {freq} repeat rule (not supported)")
        return []
    until = _dt(rr["UNTIL"], {}) if "UNTIL" in rr else None
    count = int(rr["COUNT"]) if "COUNT" in rr else None
    days = {WEEKDAYS.index(d[-2:]) for d in rr.get("BYDAY", "").split(",") if d[-2:] in WEEKDAYS}
    days = days or {start.weekday()}
    d0 = start.date()
    monday0 = d0 - dt.timedelta(days=d0.weekday())
    out, n, d = [], 0, d0
    while True:
        when = start.replace(year=d.year, month=d.month, day=d.day)
        if when >= hi or (until and when > until) or (count and n >= count):
            break
        if freq == "DAILY":
            match = (d - d0).days % step == 0
        else:
            monday = d - dt.timedelta(days=d.weekday())
            match = d.weekday() in days and ((monday - monday0).days // 7) % step == 0
        if match:
            n += 1
            if when not in ev["exdates"]:
                out.append(when)
        d += dt.timedelta(days=1)
    return out


def my_response(ev):
    for email, status in ev["attendees"]:
        if email == MY_EMAIL:
            return PARTSTAT.get(status, "needsAction")
    return "none"                             # no guests: an event you added


def ics_to_meetings(text, now):
    lo, hi = now - dt.timedelta(hours=1), now + dt.timedelta(days=SYNC_DAYS)
    events = parse_ics(text)
    moved = {(e.get("uid"), e["recurrence_id"]) for e in events if e.get("recurrence_id")}
    out = []
    for ev in events:
        if ev.get("status") == "CANCELLED":
            continue
        for when in _occurrences(ev, hi):
            if not ev.get("recurrence_id") and (ev.get("uid"), when) in moved:
                continue                      # this instance was moved or edited
            if lo <= when < hi:
                out.append((when.astimezone(now.tzinfo), ev.get("title", ""), my_response(ev)))
    return [{"title": t, "start": w.isoformat(), "response": r} for w, t, r in sorted(out)]


def sync():
    """Fill schedule.json from the iCal URL. Return True on success."""
    import urllib.request
    if not (ICAL_URL and MY_EMAIL):
        return False
    if not ICAL_URL.startswith("https://"):
        print("sync: ical_url must start with https://"); return False
    try:
        with urllib.request.urlopen(ICAL_URL, timeout=20) as r:
            text = r.read(5_000_000).decode("utf-8", "replace")
        meetings = ics_to_meetings(text, dt.datetime.now().astimezone())
    except Exception as e:                    # never print the URL itself
        print(f"sync failed: {type(e).__name__}"); return False
    tmp = SCHEDULE.with_suffix(".tmp")
    tmp.write_text(json.dumps({"meetings": meetings}, indent=1))
    tmp.replace(SCHEDULE)
    print(f"sync: {len(meetings)} events, "
          f"{sum(m['response'] in ('accepted', 'none') for m in meetings)} turn the bulb red")
    return True


def alert_on():
    if STATE.exists():                        # already alerting
        set_pilot(ALERT)
        return
    p = get_pilot()
    if p is None:
        print("bulb unreachable, skipping alert"); return
    if set_pilot(ALERT) is None:
        print("alert failed, will retry"); return
    STATE.write_text(json.dumps(build_restore(p)))
    print("alert on, saved", STATE.read_text())


def alert_off():
    if not STATE.exists():
        return
    params = json.loads(STATE.read_text())
    if set_pilot(params) is not None:
        STATE.unlink()
        print("restored", params)
    else:
        print("restore failed, will retry")


def run():
    print(f"watching {SCHEDULE} bulb={BULB_IP} lead={LEAD_MIN}m"
          f" sync={'on' if ICAL_URL else 'off'}")
    last_sync = 0.0
    while True:
        if ICAL_URL and time.monotonic() - last_sync >= SYNC_MIN * 60:
            sync(); last_sync = time.monotonic()
        now = dt.datetime.now().astimezone()
        meetings = [(s if s.tzinfo else s.astimezone(), t) for s, t in load_meetings()]
        title = in_alert_window(now, meetings)
        if title is not None:
            alert_on()
        else:
            alert_off()
        time.sleep(TICK)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "discover":
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(2)
        s.sendto(json.dumps({"method": "getPilot", "params": {}}).encode(), ("255.255.255.255", PORT))
        seen = set()
        try:
            while True:
                d, a = s.recvfrom(4096)
                if a[0] not in seen:
                    seen.add(a[0]); print(a[0], d.decode())
        except socket.timeout:
            pass
        if not seen:
            print("no bulb replied. Check Wi-Fi band and the 'allow local communication' app setting.")
    elif cmd == "status":
        print(json.dumps(get_pilot(), indent=2))
    elif cmd == "test":
        p = get_pilot(); print("before", p)
        if set_pilot(ALERT) is None:
            print("red FAILED"); sys.exit(1)
        print("red sent, waiting 5s"); time.sleep(5)
        print("restored" if set_pilot(build_restore(p)) else "restore FAILED")
    elif cmd == "sync":
        if not sync():
            print("sync did nothing. Set ical_url and my_email in config.json.")
    elif cmd == "run":
        run()


if __name__ == "__main__":
    main()
