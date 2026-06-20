# Single-button board -> toggles the Entrance bulb.
# (Deployed to the board AS config.py)

WIFI_SSID = "LexGonSep"
WIFI_PASS = "DucatiV4!"

# One button: GPIO19 wired active-high (GPIO -> 3.3V on press).
# main.py uses PULL_DOWN + press == HIGH.
BUTTONS = [
    (19, "10.0.0.35"),    # button -> Entrance
]

DEBOUNCE_MS = 40
KASA_TIMEOUT = 3
