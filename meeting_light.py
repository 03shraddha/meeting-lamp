#!/usr/bin/env python3
"""Turn a WiZ bulb red for the 2 minutes before each meeting, then restore it.

Reads meetings from schedule.json (refreshed from Google Calendar by Claude).
Only meetings with "response": "accepted" (or no response field) trigger the light.
Talks to the bulb with raw UDP JSON on port 38899. No dependencies.

Usage:
  python3 meeting_light.py discover        # find bulbs on the LAN
  python3 meeting_light.py status          # print bulb state
  python3 meeting_light.py test            # red for 5s, then restore
  python3 meeting_light.py run             # the daemon loop
"""
import json, socket, sys, time, datetime as dt
from pathlib import Path

HERE = Path(__file__).parent
CFG = json.loads((HERE / "config.json").read_text()) if (HERE / "config.json").exists() else {}
BULB_IP = CFG.get("bulb_ip", "")
PORT = CFG.get("port", 38899)
LEAD_MIN = CFG.get("lead_minutes", 2)
ALERT = CFG.get("alert", {"r": 255, "g": 0, "b": 0, "dimming": 100})
TICK = CFG.get("tick_seconds", 15)
SCHEDULE = HERE / CFG.get("schedule_file", "schedule.json")
STATE = HERE / ".saved_state.json"
RESTORE_KEYS = ("state", "dimming", "temp", "r", "g", "b", "c", "w", "sceneId")


def udp(msg, ip=None, tries=3, timeout=1.5):
    ip = ip or BULB_IP
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        for _ in range(tries):
            s.sendto(json.dumps(msg).encode(), (ip, PORT))
            try:
                return json.loads(s.recvfrom(4096)[0])
            except socket.timeout:
                continue
    finally:
        s.close()
    return None


def get_pilot():
    r = udp({"method": "getPilot", "params": {}})
    return (r or {}).get("result")


KEY_FILE = HERE / ".signing_key"            # udp_signing_key from the WiZ app export


def sign(msg):
    """Newer WiZ firmware ("env":"pro") only accepts signed writes.
    Add sigTs to params and an HMAC-SHA256 of the compact params JSON."""
    if not KEY_FILE.exists():
        return msg
    import base64, hashlib, hmac
    key = bytes.fromhex(KEY_FILE.read_text().strip())
    params = {**msg.get("params", {}), "sigTs": int(time.time())}
    body = json.dumps(params, separators=(",", ":")).encode()
    mac = base64.b64encode(hmac.new(key, body, hashlib.sha256).digest()).decode()
    return {"method": msg["method"], "env": "pro", "params": params, "hmac": mac}


def set_pilot(params):
    """Return the reply on success, None on timeout or a bulb error."""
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
        # Only meetings you accepted. A meeting with no "response" field
        # counts as accepted, so hand-written entries still work.
        if m.get("response", "accepted") != "accepted":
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
    print(f"watching {SCHEDULE} bulb={BULB_IP} lead={LEAD_MIN}m")
    while True:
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
    elif cmd == "run":
        run()


if __name__ == "__main__":
    main()
