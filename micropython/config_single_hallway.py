# Single-button board -> toggles the Hallway bulb.
# Used for the two standalone 1-button ESP32-C6 remotes.
# (Deployed to each board AS config.py)

WIFI_SSID = "LexGonSep"
WIFI_PASS = "DucatiV4!"

# One button: GPIO22 wired active-high (GPIO -> 3.3V on press), same style as
# the 4-button board. main.py uses PULL_DOWN + press == HIGH.
BUTTONS = [
    (22, "10.0.0.101"),   # button -> Hallway
]

DEBOUNCE_MS = 40
KASA_TIMEOUT = 3
