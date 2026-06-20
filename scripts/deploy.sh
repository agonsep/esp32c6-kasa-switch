#!/usr/bin/env bash
# Deploy the MicroPython Kasa button controller to an ESP32-C6.
#
# Usage:
#   scripts/deploy.sh [--flash] <config_file> [serial_port]
#
#   --flash        also (re)flash MicroPython firmware first (one-time per board)
#   <config_file>  e.g. micropython/config_single_hallway.py  (copied AS config.py)
#   [serial_port]  optional; auto-detected if exactly one /dev/cu.usbmodem* present
#
# Examples:
#   scripts/deploy.sh --flash micropython/config_single_hallway.py
#   scripts/deploy.sh micropython/config.py /dev/cu.usbmodem21201
set -eu

PIO="$HOME/.platformio/penv/bin"
FW="micropython/ESP32_GENERIC_C6-20260406-v1.28.0.bin"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

FLASH=0
if [ "${1:-}" = "--flash" ]; then FLASH=1; shift; fi

CONFIG="${1:?usage: scripts/deploy.sh [--flash] <config_file> [port]}"
[ -f "$CONFIG" ] || { echo "config not found: $CONFIG"; exit 1; }

PORT="${2:-}"
if [ -z "$PORT" ]; then
  n=0; found=""
  for p in /dev/cu.usbmodem*; do [ -e "$p" ] || continue; found="$p"; n=$((n+1)); done
  if [ "$n" -eq 1 ]; then PORT="$found";
  elif [ "$n" -eq 0 ]; then echo "No /dev/cu.usbmodem* found — plug in the board."; exit 1;
  else echo "Multiple boards connected — pass the port explicitly:"; ls -1 /dev/cu.usbmodem*; exit 1; fi
fi
echo "Port:   $PORT"
echo "Config: $CONFIG"

# Free a stuck port (leftover reader, etc.)
free_port() { P=$(lsof -t "$PORT" 2>/dev/null || true); [ -n "$P" ] && kill -9 $P 2>/dev/null || true; sleep 1; }
free_port

if [ "$FLASH" -eq 1 ]; then
  echo "== Flashing MicroPython =="
  "$PIO/python" -m esptool --chip esp32c6 --port "$PORT" erase-flash
  "$PIO/python" -m esptool --chip esp32c6 --port "$PORT" --baud 460800 write-flash -z 0x0 "$FW"
  sleep 3; free_port
fi

echo "== Copying kasa.py + main.py + config.py =="
"$PIO/mpremote" connect "$PORT" \
  fs cp micropython/kasa.py :kasa.py + \
  fs cp micropython/main.py :main.py + \
  fs cp "$CONFIG" :config.py + \
  reset

echo "== Done. Board is running standalone. =="
