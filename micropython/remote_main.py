# STAGE 2 — battery ESP-NOW remote WITH deep sleep.
# Flow: wake (button press) -> send ESP-NOW -> wait for release -> deep sleep.
# Deep sleep draws ~uA, so this is the battery-friendly version.
#
# DEV ESCAPE HATCH: hold the button for ~4s after a press and it stays awake
# (drops to the REPL) instead of sleeping, so you can reflash. Once asleep the
# board is unreachable over USB until the next press; reflash via esptool then.
import time
import machine
import esp32
from machine import Pin

import remote_config as cfg
import remote


def main():
    btn = Pin(cfg.BUTTON_GPIO, Pin.IN, Pin.PULL_DOWN)

    # We're here because of a button press (deep-sleep wake) or power-on. Send.
    ok = remote.send()
    print("woke -> sent", "(ack)" if ok else "(no-ack)")

    # Wait for the button to be released so we don't immediately re-trigger.
    # If it's held >4s, treat that as "stay awake" for development.
    t = time.ticks_ms()
    while btn.value() == 1:
        if time.ticks_diff(time.ticks_ms(), t) > 4000:
            print("Button held — staying awake (dev mode). Reflash now.")
            return  # falls through to the REPL; no deep sleep
        time.sleep_ms(10)

    time.sleep_ms(50)
    # Arm wake on the button going HIGH (EXT1 = the C6's RTC-pin wake), then sleep.
    esp32.wake_on_ext1(pins=(btn,), level=esp32.WAKEUP_ANY_HIGH)
    machine.deepsleep()


main()
