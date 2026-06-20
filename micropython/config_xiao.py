# XIAO ESP32-S3, 2-button WiFi-direct controller.
# (Deployed to the board AS config.py — runs the same main.py/kasa.py.)

WIFI_SSID = "LexGonSep"
WIFI_PASS = "DucatiV4!"

# Buttons active-high (GPIO -> 3.3V on press), same style as the other boards.
BUTTONS = [
    (7, "10.0.0.40"),    # button on GPIO7 -> Office
    (8, "10.0.0.101"),   # button on GPIO8 -> Hallway
]

DEBOUNCE_MS = 40
KASA_TIMEOUT = 3
