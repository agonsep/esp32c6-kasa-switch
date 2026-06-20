# STAGE 1 — ESP-NOW remote WITHOUT deep sleep.
# Polls the button and sends an ESP-NOW packet on each press, staying awake so
# it's easy to watch/reflash. Use this to prove the radio link + hub relay work
# before switching to the deep-sleep version (remote_main.py).
import time
from machine import Pin

import remote_config as cfg
import remote


def main():
    btn = Pin(cfg.BUTTON_GPIO, Pin.IN, Pin.PULL_DOWN)  # active-high (press -> HIGH)
    stable = 0
    last = 0
    tchg = 0
    print("Remote TEST mode (no sleep). Button on GPIO", cfg.BUTTON_GPIO,
          "-> toggles", cfg.BULB_IP)

    while True:
        now = time.ticks_ms()
        r = btn.value()
        if r != last:
            last = r
            tchg = now
        if time.ticks_diff(now, tchg) >= 40 and r != stable:
            stable = r
            if r == 1:  # settled press
                ok = remote.send()
                print("press -> ESP-NOW", "sent" if ok else "NO-ACK")
        time.sleep_ms(5)


main()
