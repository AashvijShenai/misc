#!/usr/bin/env python3
"""Real-device HTTP & Serial E2E verification harness for Pebble Setup Portal (v4.3.1).

Run this on a laptop connected to the Pebble's SoftAP (`Pebble-XXXX`, `http://192.168.4.1`)
and optionally wired over USB-C (`--port /dev/ttyACM0` or `COMx`) to monitor serial logs
and assert zero panics/reboots while exercising:
  1. Captive-portal redirects (`/generate_204`, `/hotspot-detect.html`, `/favicon.ico`)
  2. Live Hall sensor telemetry (`/api/live`)
  3. Config read (`GET /api/config`: asserts `fw == 4.3.1`, `8` peer slots with `room_hex`, and 7-event `qmap`)
  4. Live hardware previews (`POST /api/preview` for ambient styles & 12 quirks + Night Dim, plus 400 checks)
  5. Timezone, Night Mode (quiet hours), 8-peer nicknames/colors, event quirk mapping, and routing mask persistence
  6. Portal Security: WPA2 password `<8` chars rejected (`400`), Setup PIN lock (`403` without
     or with wrong PIN, `200` with correct `X-Setup-Pin`, then cleanly cleared with `-`)
  7. Clean state restoration back to the device's original pre-test settings

Zero non-stdlib dependencies for HTTP tests (`pyserial` is optional for `--port`).
"""

import argparse
import json
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


NO_REDIRECT_OPENER = urllib.request.build_opener(NoRedirectHandler())


def http_req(base_url: str, path: str, method: str = "GET", form: dict | None = None,
             headers: dict | None = None, follow_redirects: bool = True, timeout: float = 5.0):
    url = base_url.rstrip("/") + path
    data = None
    req_headers = dict(headers or {})
    if form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    opener = urllib.request.build_opener() if follow_redirects else NO_REDIRECT_OPENER
    try:
        with opener.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers.items()), e.read().decode("utf-8", errors="replace")


def rgb_to_hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


class SerialWatchdog:
    """Optional background USB-CDC serial monitor that detects unexpected ESP32 reboots/panics."""

    def __init__(self, port: str | None, baud: int = 115200):
        self.port = port
        self.baud = baud
        self.lines: list[str] = []
        self.panic_or_reboot = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self):
        if not self.port:
            return
        try:
            import serial  # type: ignore
        except ImportError:
            print("[WARN] pyserial not installed; skipping serial monitor (pip install pyserial).")
            return
        ser = serial.Serial(self.port, self.baud, timeout=0.2)

        def reader():
            with ser:
                while not self._stop.is_set():
                    raw = ser.readline()
                    if not raw:
                        continue
                    line = raw.decode("utf-8", errors="replace").rstrip()
                    self.lines.append(line)
                    print(f"  [SER] {line}")
                    low = line.lower()
                    if "guru meditation" in low or "panic" in low or "rst:0x" in low or "boot reset_reason=" in low:
                        self.panic_or_reboot = True

        self._thread = threading.Thread(target=reader, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1.0)


def check(cond: bool, label: str):
    if not cond:
        raise AssertionError(f"FAIL: {label}")
    print(f"[PASS] {label}")


def build_restore_form(orig: dict) -> dict:
    form = {
        "ssid1": orig.get("ssid1", ""),
        "ssid2": orig.get("ssid2", ""),
        "c0": rgb_to_hex(orig["slot_rgb"][0]),
        "l0": orig["slot_label"][0],
        "m0": str(orig["slot_mask"][0]),
        "ctog": rgb_to_hex(orig["together_rgb"]),
        "bpm": str(orig["bpm"]),
        "day_bri": str(orig["day_bri"]),
        "fx_loc": str(orig["fx_loc"]),
        "fx_peer": str(orig["fx_peer"]),
        "fx_tog": str(orig["fx_tog"]),
        "ping_en": "1" if orig["ping_en"] else "0",
        "tz": orig["tz"],
        "q_en": "1" if orig["q_en"] else "0",
        "q_start": str(orig["q_start"]),
        "q_end": str(orig["q_end"]),
        "q_bri": str(orig["q_bri"]),
        "rest_min": str(orig["rest_min"]),
        "new_pin": "-",
        "reboot": "0",
    }
    for idx, peer in enumerate(orig.get("peers", [])):
        form[f"pn{idx}"] = peer["name"]
        form[f"pc{idx}"] = rgb_to_hex(peer["color"])
    for idx, qid in enumerate(orig.get("qmap", [])):
        form[f"qm{idx}"] = str(qid)
    return form


def main() -> int:
    ap = argparse.ArgumentParser(description="E2E verification for Pebble Setup Portal")
    ap.add_argument("--host", default="http://192.168.4.1", help="Portal base URL")
    ap.add_argument("--port", default=None, help="Optional serial port (e.g. /dev/ttyACM0)")
    ap.add_argument("--pin", default="", help="Existing Setup PIN if already locked")
    ap.add_argument("--demo-quirks", action="store_true",
                    help="Pause 3.5s on each quirk preview so you can inspect the LED ring visually")
    args = ap.parse_args()

    watch = SerialWatchdog(args.port)
    watch.start()
    auth_hdrs = {"X-Setup-Pin": args.pin} if args.pin else {}
    orig_cfg = None
    pin_was_set_by_test = False

    try:
        # 1. Portal HTML & Captive-Portal Probes
        st, _, html = http_req(args.host, "/")
        check(st == 200 and "Pebble Setup" in html and "Zero-Knowledge" not in html,
              "GET / returns de-AI-fied Pebble Setup HTML (200)")

        for probe in ("/generate_204", "/hotspot-detect.html", "/connecttest.txt"):
            st, hdrs, _ = http_req(args.host, probe, follow_redirects=False)
            loc = hdrs.get("Location") or hdrs.get("location") or ""
            check(st == 302 and "192.168.4.1" in loc, f"GET {probe} -> 302 captive redirect")

        st, _, _ = http_req(args.host, "/favicon.ico")
        check(st == 204, "GET /favicon.ico -> 204 No Content")

        # 2. Live Hall Sensor Endpoint
        st, _, live_body = http_req(args.host, "/api/live")
        live = json.loads(live_body)
        check(st == 200 and "mv" in live and len(live["mv"]) == 1, f"GET /api/live -> {live}")

        # 3. Config Snapshot
        st, _, cfg_body = http_req(args.host, "/api/config")
        orig_cfg = json.loads(cfg_body)
        check(st == 200 and orig_cfg.get("fw") == "4.3.1", f"GET /api/config fw == 4.3.1 (got {orig_cfg.get('fw')})")
        check(len(orig_cfg.get("peers", [])) == 8, f"GET /api/config exposes all 8 peer slots")
        check(all("room_hex" in p for p in orig_cfg.get("peers", [])),
              "GET /api/config includes room_hex on every peer slot")
        check(all((not p["enabled"]) or (len(p["room_hex"]) == 32 and p["room_hex"] == p["room_hex"].lower())
                  for p in orig_cfg.get("peers", [])),
              "Paired peer slots expose valid 32-char lowercase room_hex")
        check(len(orig_cfg.get("qmap", [])) == 7, f"GET /api/config exposes 7-event quirk map")

        # 4. Live Hardware Previews (Effects & Quirks + invalid ID guards)
        st, _, _ = http_req(args.host, "/api/preview", "POST", {"fx": "99"}, headers=auth_hdrs)
        check(st == 400, "POST /api/preview rejects invalid fx=99 (400)")
        st, _, _ = http_req(args.host, "/api/preview", "POST", {"quirk": "0"}, headers=auth_hdrs)
        check(st == 400, "POST /api/preview rejects invalid quirk=0 (400)")
        st, _, _ = http_req(args.host, "/api/preview", "POST", {"quirk": "14"}, headers=auth_hdrs)
        check(st == 400, "POST /api/preview rejects invalid quirk=14 (400)")

        quirk_ids = list(range(1, 14)) if args.demo_quirks else [1, 2, 9, 13]
        for qid in quirk_ids:
            st, _, _ = http_req(args.host, "/api/preview", "POST", {"quirk": str(qid), "color": "#ff8442"},
                                headers=auth_hdrs)
            check(st == 200, f"POST /api/preview quirk={qid} -> 200")
            if args.demo_quirks:
                time.sleep(3.5)

        for fx_id in (0, 6, 7, 8):
            st, _, _ = http_req(args.host, "/api/preview", "POST", {"fx": str(fx_id), "color": "#b58aff"},
                                headers=auth_hdrs)
            check(st == 200, f"POST /api/preview fx={fx_id} -> 200")
            if args.demo_quirks:
                time.sleep(2.5)
        http_req(args.host, "/api/preview", "POST", {}, headers=auth_hdrs)

        # 5. WPA2 Short Password Rejection (400 without mutating state)
        st, _, msg = http_req(args.host, "/api/config", "POST", {"ap_pass": "short7"}, headers=auth_hdrs)
        check(st == 400, f"POST /api/config rejects 6-char ap_pass (400: {msg})")

        # 6. Timezone, Quiet Hours, 8-Peer Naming/Colors & Routing Mask Persistence
        test_patch = {
            "tz": "PST8PDT,M3.2.0,M11.1.0",
            "q_en": "1",
            "q_start": "22",
            "q_end": "6",
            "q_bri": "8",
            "fx_loc": "6",
            "fx_peer": "7",
            "fx_tog": "8",
            "m0": "128",
            "pn7": "FriendEight",
            "pc7": "#123456",
            "qm0": "3",
            "qm1": "6",
            "qm2": "0",
            "qm3": "7",
            "qm4": "4",
            "qm5": "5",
            "qm6": "12",
            "reboot": "0",
        }
        st, _, _ = http_req(args.host, "/api/config", "POST", test_patch, headers=auth_hdrs)
        check(st == 200, "POST /api/config saves timezone, quiet hours, 8th peer, quirks & styles")

        st, _, cfg2_body = http_req(args.host, "/api/config")
        cfg2 = json.loads(cfg2_body)
        check(cfg2["tz"] == "PST8PDT,M3.2.0,M11.1.0", "Timezone persisted in NVS")
        check(cfg2["q_en"] is True and cfg2["q_start"] == 22 and cfg2["q_end"] == 6 and cfg2["q_bri"] == 8,
              "Quiet hours persisted in NVS")
        check(cfg2["fx_loc"] == 6 and cfg2["fx_peer"] == 7 and cfg2["fx_tog"] == 8,
              "New lighting styles (6/7/8) persisted in NVS")
        check(cfg2["qmap"] == [3, 6, 0, 7, 4, 5, 12], "Per-event quirk map persisted in NVS (including Off=0)")
        check(cfg2["slot_mask"][0] == 128, "8th-peer routing mask (128) persisted")
        check(cfg2["peers"][7]["name"] == "FriendEight" and cfg2["peers"][7]["color"] == [0x12, 0x34, 0x56],
              "8th peer nickname & RGB color persisted")

        # 7. Portal Security: Setup PIN Enforcement (skip if user already had a custom PIN set)
        if not orig_cfg.get("pin_required"):
            st, _, _ = http_req(args.host, "/api/config", "POST", {"new_pin": "2468", "reboot": "0"})
            check(st == 200, "Setup PIN set to 2468")
            pin_was_set_by_test = True

            st, _, _ = http_req(args.host, "/api/config", "POST", {"bpm": "15"})
            check(st == 403, "POST /api/config blocked without PIN (403)")

            st, _, _ = http_req(args.host, "/api/config", "POST", {"bpm": "15"}, headers={"X-Setup-Pin": "9999"})
            check(st == 403, "POST /api/config blocked with wrong PIN (403)")

            st, _, _ = http_req(args.host, "/api/preview", "POST", {"quirk": "1"})
            check(st == 403, "POST /api/preview blocked without PIN (403)")

            st, _, _ = http_req(args.host, "/api/config", "POST", {"bpm": "15"}, headers={"X-Setup-Pin": "2468"})
            check(st == 200, "POST /api/config succeeds with valid X-Setup-Pin (200)")

            st, _, _ = http_req(args.host, "/api/config", "POST", {"new_pin": "-"}, headers={"X-Setup-Pin": "2468"})
            check(st == 200, "Setup PIN cleared cleanly with '-'")
            pin_was_set_by_test = False

        # 8. Restore original settings cleanly
        restore_form = build_restore_form(orig_cfg)
        if orig_cfg.get("pin_required"):
            restore_form.pop("new_pin", None)
        st, _, _ = http_req(args.host, "/api/config", "POST", restore_form, headers=auth_hdrs)
        check(st == 200, "Restored original Pebble settings cleanly")

        check(not watch.panic_or_reboot, "Zero unexpected ESP32 reboots or panics on serial")
        print("\nALL PEBBLE PORTAL E2E CHECKS PASSED!")
        return 0
    finally:
        if pin_was_set_by_test and orig_cfg is not None:
            try:
                http_req(args.host, "/api/config", "POST", build_restore_form(orig_cfg),
                         headers={"X-Setup-Pin": "2468"})
            except Exception:
                pass
        watch.stop()


if __name__ == "__main__":
    sys.exit(main())
