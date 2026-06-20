# Battery ESP-NOW remote -> toggles Entrance via the hub.

HUB_MAC = b"\xb4\x3a\x45\x8a\xcd\x48"   # hub STA MAC = b4:3a:45:8a:cd:48
CHANNEL = 11                            # MUST match the hub's WiFi channel
BUTTON_GPIO = 2                         # GPIO0-7 only (deep-sleep wake capable)
BULB_IP = b"10.0.0.35"                  # Entrance — sent as the ESP-NOW payload
