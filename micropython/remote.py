# Shared ESP-NOW send helper for the battery remote.
# Fires the target bulb IP to the hub. No WiFi association (fast + low power):
# the radio channel is forced to match the hub's WiFi channel.
import network
import espnow
import time

import remote_config as cfg


def send():
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    try:
        sta.config(channel=cfg.CHANNEL)   # match hub's channel (not associated)
    except Exception:
        pass

    e = espnow.ESPNow()
    e.active(True)
    try:
        e.add_peer(cfg.HUB_MAC, channel=cfg.CHANNEL)
    except OSError:
        pass  # already added

    # Send once; retry ONLY if not ACKed. Stop on first ACK so the hub doesn't
    # see duplicate packets (which would toggle the bulb multiple times).
    ok = False
    for _ in range(5):
        try:
            if e.send(cfg.HUB_MAC, cfg.BULB_IP, True):
                ok = True
                break
        except OSError:
            pass
        time.sleep_ms(20)

    e.active(False)
    return ok
