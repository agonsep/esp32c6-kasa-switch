# =============================================================================
#  Dimmer firmware (WiFi-direct). Per button:
#    - TAP (quick press+release): toggle the bulb (off -> on at 100%, on -> off)
#    - HOLD (>HOLD_MS): dim — brightness ramps, ping-ponging between MIN_B and
#      100%, and stops where you release.
#
#  Each brightness step is a Kasa TCP round-trip, so the ramp is stepped, not
#  analog-smooth. Works on the WiFi-direct boards (not the ESP-NOW remote).
# =============================================================================
import time
import network
from machine import Pin

import config
import kasa

HOLD_MS = 400     # press longer than this -> dim mode
STEP_MS = 220     # time between brightness updates while holding
STEP    = 6       # brightness % change per step
MIN_B   = 10      # dim floor (ping-pong bottom)
MAX_B   = 100     # ceiling


def connect_wifi():
    w = network.WLAN(network.STA_IF)
    w.active(True)
    if not w.isconnected():
        print("Connecting to WiFi", config.WIFI_SSID, "...")
        w.connect(config.WIFI_SSID, config.WIFI_PASS)
        t0 = time.ticks_ms()
        while not w.isconnected():
            if time.ticks_diff(time.ticks_ms(), t0) > 20000:
                w.disconnect()
                w.connect(config.WIFI_SSID, config.WIFI_PASS)
                t0 = time.ticks_ms()
            time.sleep_ms(200)
    print("Connected. IP =", w.ifconfig()[0])
    return w


def main():
    wlan = connect_wifi()

    pins = [Pin(g, Pin.IN, Pin.PULL_DOWN) for g, _ in config.BUTTONS]
    n = len(pins)
    stable     = [0] * n   # debounced level (0 = released)
    last_read  = [0] * n
    last_chg   = [0] * n
    pressed_at = [0] * n   # when the current press began
    holding    = [False] * n
    level      = [MAX_B] * n
    direction  = [-1] * n  # dim direction: -1 down, +1 up
    last_step  = [0] * n

    print("Dimmer ready. tap = toggle (on@100% / off), hold = dim.")

    while True:
        if not wlan.isconnected():
            print("WiFi lost, reconnecting...")
            wlan = connect_wifi()

        now = time.ticks_ms()
        for i, p in enumerate(pins):
            ip = config.BUTTONS[i][1]
            r = p.value()                       # 1 = pressed (active-high)

            if r != last_read[i]:
                last_read[i] = r
                last_chg[i] = now

            # Debounced edge?
            if time.ticks_diff(now, last_chg[i]) >= config.DEBOUNCE_MS and r != stable[i]:
                stable[i] = r
                if r == 1:                      # press begins
                    pressed_at[i] = now
                    holding[i] = False
                else:                           # release
                    if holding[i]:
                        holding[i] = False      # stop dimming, keep current level
                        print("btn", i + 1, ip, "dim ->", level[i])
                    else:                       # short tap -> toggle
                        on, _ = kasa.get_state(ip)
                        if on == 1:
                            kasa.set_state(ip, 0)
                            print("btn", i + 1, ip, "tap -> OFF")
                        else:
                            kasa.set_brightness(ip, 100)
                            print("btn", i + 1, ip, "tap -> ON 100%")

            # While the button is held down, run the dimmer.
            if stable[i] == 1:
                if not holding[i] and time.ticks_diff(now, pressed_at[i]) >= HOLD_MS:
                    # Enter dim mode: start from the bulb's current level.
                    on, b = kasa.get_state(ip)
                    if b < MIN_B:
                        b = MAX_B
                    level[i] = b
                    direction[i] = -1           # holding starts by dimming down
                    holding[i] = True
                    last_step[i] = now
                    kasa.set_brightness(ip, level[i])   # also turns it on
                elif holding[i] and time.ticks_diff(now, last_step[i]) >= STEP_MS:
                    lv = level[i] + direction[i] * STEP
                    if lv <= MIN_B:
                        lv = MIN_B
                        direction[i] = 1        # bounce back up
                    elif lv >= MAX_B:
                        lv = MAX_B
                        direction[i] = -1       # bounce back down
                    level[i] = lv
                    kasa.set_brightness(ip, lv)
                    last_step[i] = now

        time.sleep_ms(5)


main()
