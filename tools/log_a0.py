#!/usr/bin/env python3
"""Print the motor_test firmware's A0 reading every 100 ms (Ctrl+C to stop).

    tools/log_a0.py [interval_s] [host]
"""

import json
import sys
import time
import urllib.request
from datetime import datetime

INTERVAL_S = float(sys.argv[1]) if len(sys.argv) > 1 else 0.1
HOST = sys.argv[2] if len(sys.argv) > 2 else "192.168.4.1"
URL = f"http://{HOST}/api/status"


def button(a0: int) -> str:
    if a0 < 150:
        return "none"
    if a0 < 800:
        return "B (-x)"
    return "A (+x)"


def main() -> None:
    last = None
    next_t = time.monotonic()
    while True:
        stamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        try:
            with urllib.request.urlopen(URL, timeout=1) as r:
                a0 = json.load(r)["inputs"]["a0"]
            state = button(a0)
            mark = "  <-- changed" if last is not None and state != last else ""
            print(f"{stamp}  A0={a0:4d}  {state}{mark}", flush=True)
            last = state
        except Exception as e:  # keep logging through ESP reboots / Wi-Fi drops
            print(f"{stamp}  no reply ({e.__class__.__name__})", flush=True)
        next_t += INTERVAL_S
        time.sleep(max(0.0, next_t - time.monotonic()))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
