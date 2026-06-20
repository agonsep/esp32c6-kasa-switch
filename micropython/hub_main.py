# =============================================================================
#  ESP32-C6 HUB  (mains-powered, always on)
#
#  Stays connected to WiFi and listens for ESP-NOW packets from battery
#  remotes. Each packet's payload is simply the target bulb's IP string; on
#  receipt the hub toggles that bulb over the Kasa local protocol.
#
#  Watch it with:  mpremote connect <port> repl
# =============================================================================
import network
import espnow
import time
import ubinascii

import kasa
import hub_config as cfg


def connect_wifi():
    w = network.WLAN(network.STA_IF)
    w.active(True)
    try:
        w.config(pm=w.PM_NONE)   # disable WiFi power-save: required so the radio
                                 # stays in RX and reliably receives ESP-NOW frames
    except Exception:
        pass
    if not w.isconnected():
        print("Hub connecting to WiFi", cfg.WIFI_SSID, "...")
        w.connect(cfg.WIFI_SSID, cfg.WIFI_PASS)
        t = time.ticks_ms()
        while not w.isconnected():
            if time.ticks_diff(time.ticks_ms(), t) > 20000:
                w.disconnect()
                w.connect(cfg.WIFI_SSID, cfg.WIFI_PASS)
                t = time.ticks_ms()
            time.sleep_ms(200)
    return w


def main():
    w = connect_wifi()
    mac = ubinascii.hexlify(w.config("mac"), ":").decode()
    print("Hub up.  IP =", w.ifconfig()[0],
          " channel =", w.config("channel"),
          " MAC =", mac)

    e = espnow.ESPNow()
    e.active(True)
    print("ESP-NOW listening. (remotes send a bulb-IP string to MAC", mac + ")")

    # De-dupe: ignore an identical (sender, bulb) packet within this window, so a
    # remote that retries an un-ACKed send doesn't toggle the bulb twice.
    DEDUPE_MS = 600
    last_key = None
    last_t = 0

    while True:
        # 5s timeout so we periodically re-check WiFi even when idle.
        host, msg = e.recv(5000)
        if not w.isconnected():
            print("WiFi dropped, reconnecting...")
            connect_wifi()
        if not msg:
            continue

        ip = msg.decode().strip()
        sender = ubinascii.hexlify(host, ":").decode()

        now = time.ticks_ms()
        key = sender + "|" + ip
        if key == last_key and time.ticks_diff(now, last_t) < DEDUPE_MS:
            last_t = now
            continue  # duplicate retry — ignore
        last_key = key
        last_t = now

        ok, was, target = kasa.toggle(ip, cfg.KASA_TIMEOUT)
        was_str = "?" if was < 0 else ("on" if was else "off")
        result = ("ON" if target else "OFF") if ok else "FAILED"
        print("ESP-NOW from", sender, "-> toggle", ip, ":", result, "(was", was_str + ")")


main()
