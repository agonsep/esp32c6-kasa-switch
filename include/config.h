#pragma once
// =============================================================================
//  EDIT THIS FILE with your own values, then build & upload.
// =============================================================================

// ---- WiFi network (the ESP32-C6 must be on the same LAN as the bulbs) -------
#define WIFI_SSID  "LexGonSep"
#define WIFI_PASS  "DucatiV4!"

// ---- Kasa bulb IP addresses (one bulb per button) ---------------------------
// TESTING: all four point at the "office" bulb so any button toggles it.
// Replace IP_2..IP_4 with the other bulbs once this one works.
#define BULB_IP_1  "10.0.0.35"    // bulb 1
#define BULB_IP_2  "10.0.0.217"   // bulb 2
#define BULB_IP_3  "10.0.0.35"    // (placeholder = bulb 1)
#define BULB_IP_4  "10.0.0.217"   // (placeholder = bulb 2)

// ---- Button GPIO pins -------------------------------------------------------
// Each button wired between the GPIO and GND. The internal pull-up is used,
// so a press reads LOW. Avoid C6 strapping/USB pins (8, 9, 12, 13, 15).
#define BUTTON_PIN_1  17
#define BUTTON_PIN_2  18
#define BUTTON_PIN_3  19
#define BUTTON_PIN_4  20

// ---- Behavior tuning --------------------------------------------------------
#define DEBOUNCE_MS        40    // ignore button bounce within this window
#define KASA_TIMEOUT_MS    2500  // give up on a bulb that doesn't respond
