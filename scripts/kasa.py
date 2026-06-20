#!/usr/bin/env python3
"""Minimal TP-Link Kasa local control (no cloud, no deps).

Usage:
    python3 kasa.py <ip> on
    python3 kasa.py <ip> off
    python3 kasa.py <ip> toggle
    python3 kasa.py <ip> info

Kasa devices listen on TCP 9999 and speak JSON wrapped in an autokey-XOR
cipher (key starts at 0xAB). TCP frames are prefixed with a 4-byte
big-endian length. There is NO HTTP endpoint -- this is the real protocol.
"""
import socket, struct, json, sys

PORT = 9999

def _enc(s: str) -> bytes:
    k, out = 0xAB, bytearray()
    for b in s.encode():
        k ^= b
        out.append(k)
    return bytes(out)

def _dec(b: bytes) -> str:
    k, out = 0xAB, bytearray()
    for c in b:
        out.append(k ^ c)
        k = c
    return out.decode(errors="replace")

def query(ip: str, payload: str, timeout: float = 3.0) -> dict:
    with socket.create_connection((ip, PORT), timeout) as s:
        e = _enc(payload)
        s.sendall(struct.pack(">I", len(e)) + e)
        hdr = s.recv(4)
        n = struct.unpack(">I", hdr)[0]
        data = b""
        while len(data) < n:
            data += s.recv(n - len(data))
    return json.loads(_dec(data))

SET = '{"smartlife.iot.smartbulb.lightingservice":{"transition_light_state":{"on_off":%d,"transition_period":0}}}'
INFO = '{"system":{"get_sysinfo":{}}}'

def get_on_off(ip: str) -> int:
    return query(ip, INFO)["system"]["get_sysinfo"]["light_state"]["on_off"]

def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    ip, cmd = sys.argv[1], sys.argv[2].lower()
    if cmd == "info":
        print(json.dumps(query(ip, INFO)["system"]["get_sysinfo"], indent=2))
    elif cmd in ("on", "off"):
        query(ip, SET % (1 if cmd == "on" else 0))
        print(f"{ip}: {cmd}")
    elif cmd == "toggle":
        new = 0 if get_on_off(ip) == 1 else 1
        query(ip, SET % new)
        print(f"{ip}: {'on' if new else 'off'}")
    else:
        print(__doc__)
        sys.exit(1)

if __name__ == "__main__":
    main()
