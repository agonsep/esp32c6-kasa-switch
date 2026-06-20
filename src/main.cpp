// =============================================================================
//  ESP32-C6 -> TP-Link Kasa smart-bulb button controller
//
//  Four buttons, each toggles one Kasa (KL/KB) bulb over the local network.
//  Communicates directly with the bulbs on TCP port 9999 using Kasa's
//  autokey-XOR protocol -- no cloud, no TP-Link account required.
// =============================================================================

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClient.h>
#include <WiFiUdp.h>
#include <ArduinoJson.h>
#include "config.h"

// UDP debug log: broadcasts each line to the LAN so a laptop can watch status
// without depending on the finicky USB-CDC serial. Listen with:
//   nc -ul 50000      (or a small python socket bound to UDP/50000)
static WiFiUDP udp;
#define DEBUG_UDP_PORT 50000

static void dbg(const String &msg) {
  Serial.println(msg);  // still goes to USB serial if a terminal is attached
  if (WiFi.status() == WL_CONNECTED) {
    udp.beginPacket(IPAddress(255, 255, 255, 255), DEBUG_UDP_PORT);
    udp.print(msg);
    udp.endPacket();
  }
}

// ---- Button / bulb tables ---------------------------------------------------
static const uint8_t     BUTTON_PINS[4] = {BUTTON_PIN_1, BUTTON_PIN_2, BUTTON_PIN_3, BUTTON_PIN_4};
static const char *const BULB_IPS[4]    = {BULB_IP_1, BULB_IP_2, BULB_IP_3, BULB_IP_4};

// Debounce state, per button.
static bool     stableLevel[4];   // last debounced level (true = released/HIGH)
static bool     lastReading[4];
static uint32_t lastChangeMs[4];

// =============================================================================
//  Kasa local protocol
// =============================================================================

// Autokey XOR cipher. Encrypt: key starts at 0xAB, then becomes each cipher byte.
static String kasaEncrypt(const String &plain) {
  String out;
  out.reserve(plain.length());
  uint8_t key = 0xAB;
  for (size_t i = 0; i < plain.length(); i++) {
    uint8_t c = (uint8_t)plain[i] ^ key;
    key = c;
    out += (char)c;
  }
  return out;
}

// Decrypt: plaintext = cipher ^ key, then key becomes the cipher byte.
static String kasaDecrypt(const uint8_t *data, size_t len) {
  String out;
  out.reserve(len);
  uint8_t key = 0xAB;
  for (size_t i = 0; i < len; i++) {
    uint8_t p = data[i] ^ key;
    key = data[i];
    out += (char)p;
  }
  return out;
}

// Send one JSON command to a bulb and return the decrypted JSON reply
// ("" on any failure). TCP framing = 4-byte big-endian length + ciphertext.
static String kasaRequest(const char *ip, const String &payload) {
  WiFiClient client;
  client.setTimeout(KASA_TIMEOUT_MS);
  if (!client.connect(ip, 9999, KASA_TIMEOUT_MS)) {
    dbg(String("  [kasa] connect to ") + ip + " failed");
    return "";
  }

  String enc = kasaEncrypt(payload);
  uint32_t n = enc.length();
  uint8_t header[4] = {(uint8_t)(n >> 24), (uint8_t)(n >> 16), (uint8_t)(n >> 8), (uint8_t)n};
  client.write(header, 4);
  client.write((const uint8_t *)enc.c_str(), enc.length());
  client.flush();

  uint32_t start = millis();

  // Read the 4-byte length header.
  uint8_t lenbuf[4];
  size_t got = 0;
  while (got < 4) {
    int r = client.read(lenbuf + got, 4 - got);
    if (r > 0) {
      got += r;
    } else if (millis() - start > KASA_TIMEOUT_MS) {
      client.stop();
      return "";
    } else {
      delay(2);
    }
  }
  uint32_t respLen = ((uint32_t)lenbuf[0] << 24) | ((uint32_t)lenbuf[1] << 16) |
                     ((uint32_t)lenbuf[2] << 8) | lenbuf[3];
  if (respLen == 0 || respLen > 8192) {  // sanity guard
    client.stop();
    return "";
  }

  // Read the ciphertext body.
  uint8_t *buf = (uint8_t *)malloc(respLen);
  if (!buf) {
    client.stop();
    return "";
  }
  got = 0;
  while (got < respLen) {
    int r = client.read(buf + got, respLen - got);
    if (r > 0) {
      got += r;
    } else if (millis() - start > KASA_TIMEOUT_MS) {
      break;
    } else {
      delay(2);
    }
  }
  String resp = kasaDecrypt(buf, got);
  free(buf);
  client.stop();
  return resp;
}

// Returns 1 = on, 0 = off, -1 = unknown/unreachable.
static int getBulbState(const char *ip) {
  String resp = kasaRequest(ip, "{\"system\":{\"get_sysinfo\":{}}}");
  if (resp.isEmpty()) return -1;

  JsonDocument doc;
  if (deserializeJson(doc, resp)) return -1;

  JsonVariant onOff = doc["system"]["get_sysinfo"]["light_state"]["on_off"];
  if (onOff.isNull()) return -1;
  return onOff.as<int>();
}

// Drives a bulb on (1) or off (0). Returns true if the bulb acknowledged.
static bool setBulbState(const char *ip, int on) {
  String cmd = String("{\"smartlife.iot.smartbulb.lightingservice\":"
                      "{\"transition_light_state\":{\"on_off\":") +
               on + ",\"transition_period\":0}}";
  String resp = kasaRequest(ip, cmd);
  return resp.indexOf("\"err_code\":0") >= 0;
}

// Reads the bulb's real state and flips it. Falls back to "turn on" if the
// current state can't be read.
static void toggleBulb(int idx) {
  const char *ip = BULB_IPS[idx];

  int state = getBulbState(ip);
  int target = (state == 1) ? 0 : 1;  // unknown/off -> on

  bool ok = setBulbState(ip, target);
  dbg(String("Button ") + (idx + 1) + " -> " + ip + ": " +
      (ok ? (target ? "ON" : "OFF") : "FAILED (no response)") +
      " (was " + (state < 0 ? "?" : state ? "on" : "off") + ")");
}

// =============================================================================
//  WiFi
// =============================================================================

static void connectWiFi() {
  Serial.printf("Connecting to WiFi \"%s\"", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);  // keep latency low for snappy button response
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
  }
  udp.begin(DEBUG_UDP_PORT);  // init the socket before we broadcast through it
  dbg(String("\nConnected. IP = ") + WiFi.localIP().toString());
}

// =============================================================================
//  Arduino entry points
// =============================================================================

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n== ESP32-C6 Kasa button controller ==");

  for (int i = 0; i < 4; i++) {
    pinMode(BUTTON_PINS[i], INPUT_PULLUP);
    stableLevel[i]  = true;   // released
    lastReading[i]  = true;
    lastChangeMs[i] = 0;
  }

  connectWiFi();
  Serial.println("Ready. Press a button.");
}

void loop() {
  // Reconnect WiFi if it drops.
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi lost, reconnecting...");
    connectWiFi();
  }

  uint32_t now = millis();

  // Periodic heartbeat, broadcast over UDP so status is visible on the LAN
  // without relying on USB-CDC serial.
  static uint32_t lastBeat = 0;
  if (now - lastBeat >= 5000) {
    lastBeat = now;
    dbg(String("[hb] WiFi=") + (WiFi.status() == WL_CONNECTED ? "OK" : "down") +
        " IP=" + WiFi.localIP().toString());
  }

  for (int i = 0; i < 4; i++) {
    bool reading = digitalRead(BUTTON_PINS[i]);  // HIGH = released, LOW = pressed

    if (reading != lastReading[i]) {
      lastReading[i]  = reading;
      lastChangeMs[i] = now;
    }

    if ((now - lastChangeMs[i]) >= DEBOUNCE_MS && reading != stableLevel[i]) {
      stableLevel[i] = reading;
      if (reading == LOW) {       // settled into a press -> act
        toggleBulb(i);
      }
    }
  }

  delay(5);
}
