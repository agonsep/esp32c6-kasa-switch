# =============================================================================
#  Edit your WiFi, bulbs, and button pins here.
# =============================================================================

WIFI_SSID = "LexGonSep"
WIFI_PASS = "DucatiV4!"

# Each entry: (button_gpio, bulb_ip)
# Button is wired GPIO -> GND; internal pull-up is used (press reads 0/LOW).
# Avoid C6 strapping/USB pins (8, 9, 12, 13, 15).
BUTTONS = [
    (17, "10.0.0.35"),    # button 1 -> Entrance  (Kasa alias "Bedroom")
    (18, "10.0.0.40"),    # button 2 -> Office
    (19, "10.0.0.217"),   # button 3 -> Living Room
    (20, "10.0.0.101"),   # button 4 -> Hallway
]

DEBOUNCE_MS = 40   # ignore button bounce within this window
KASA_TIMEOUT = 3   # seconds to wait on a bulb before giving up
