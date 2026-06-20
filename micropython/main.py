# =============================================================================
#  ESP32-C6 -> TP-Link Kasa smart-bulb button controller (MicroPython)
#
#  Four buttons, each toggles one Kasa bulb over the local network.
#  Runs automatically on boot. Prints status to the USB REPL; watch with:
#      mpremote connect /dev/cu.usbmodem21201 repl
# =============================================================================
import time
import network
from machine import Pin

import config
import kasa


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Connecting to WiFi", config.WIFI_SSID, "...")
        wlan.connect(config.WIFI_SSID, config.WIFI_PASS)
        t0 = time.ticks_ms()
        while not wlan.isconnected():
            if time.ticks_diff(time.ticks_ms(), t0) > 20000:
                print("  still trying...")
                wlan.disconnect()
                wlan.connect(config.WIFI_SSID, config.WIFI_PASS)
                t0 = time.ticks_ms()
            time.sleep_ms(200)
    print("Connected. IP =", wlan.ifconfig()[0])
    return wlan


def main():
    wlan = connect_wifi()

    # Buttons are active-high (GPIO -> 3.3V on press). Internal pull-down holds
    # the line LOW when released; a press drives it HIGH.
    pins = [Pin(gpio, Pin.IN, Pin.PULL_DOWN) for gpio, _ in config.BUTTONS]
    stable = [0] * len(pins)        # last debounced level (0 = released)
    last_reading = [0] * len(pins)
    last_change = [0] * len(pins)

    print("Ready. Press a button.")

    while True:
        if not wlan.isconnected():
            print("WiFi lost, reconnecting...")
            wlan = connect_wifi()

        now = time.ticks_ms()
        for i, p in enumerate(pins):
            r = p.value()                      # 0 = released, 1 = pressed
            if r != last_reading[i]:
                last_reading[i] = r
                last_change[i] = now
            if time.ticks_diff(now, last_change[i]) >= config.DEBOUNCE_MS and r != stable[i]:
                stable[i] = r
                if r == 1:                     # settled into a press -> act
                    ip = config.BUTTONS[i][1]
                    ok, was, target = kasa.toggle(ip, config.KASA_TIMEOUT)
                    was_str = "?" if was < 0 else ("on" if was else "off")
                    result = ("ON" if target else "OFF") if ok else "FAILED"
                    print("Button", i + 1, "->", ip, ":", result, "(was", was_str + ")")

        time.sleep_ms(5)


main()
