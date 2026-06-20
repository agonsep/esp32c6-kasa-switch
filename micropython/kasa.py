# TP-Link Kasa local control for MicroPython (no cloud, no deps).
# Same protocol as the desktop scripts/kasa.py: TCP port 9999, autokey-XOR
# cipher (key starts at 0xAB), 4-byte big-endian length prefix.
import socket
import struct
import json

PORT = 9999

_SET = '{"smartlife.iot.smartbulb.lightingservice":{"transition_light_state":{"on_off":%d,"transition_period":0}}}'
_SETB = '{"smartlife.iot.smartbulb.lightingservice":{"transition_light_state":{"on_off":1,"brightness":%d,"transition_period":0}}}'
_INFO = '{"system":{"get_sysinfo":{}}}'


def _enc(s):
    k = 0xAB
    out = bytearray()
    for b in s.encode():
        k ^= b
        out.append(k)
    return bytes(out)


def _dec(b):
    k = 0xAB
    out = bytearray()
    for c in b:
        out.append(k ^ c)
        k = c
    return bytes(out)


def query(ip, payload, timeout=3):
    """Send one JSON command, return the parsed reply (or raise on failure)."""
    addr = socket.getaddrinfo(ip, PORT)[0][-1]
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect(addr)
        e = _enc(payload)
        s.send(struct.pack(">I", len(e)) + e)
        hdr = b""
        while len(hdr) < 4:
            chunk = s.recv(4 - len(hdr))
            if not chunk:
                raise OSError("closed")
            hdr += chunk
        n = struct.unpack(">I", hdr)[0]
        data = b""
        while len(data) < n:
            chunk = s.recv(n - len(data))
            if not chunk:
                break
            data += chunk
    finally:
        s.close()
    return json.loads(_dec(data))


def get_on_off(ip, timeout=3):
    """Return 1 = on, 0 = off, -1 = unknown/unreachable."""
    try:
        r = query(ip, _INFO, timeout)
        return r["system"]["get_sysinfo"]["light_state"]["on_off"]
    except Exception:
        return -1


def set_state(ip, on, timeout=3):
    """Drive a bulb on/off. Returns True if it acknowledged."""
    try:
        r = query(ip, _SET % (1 if on else 0), timeout)
        # err_code 0 == success, nested under the lighting service reply
        return r["smartlife.iot.smartbulb.lightingservice"][
            "transition_light_state"]["err_code"] == 0
    except Exception:
        return False


def toggle(ip, timeout=3):
    """Read the bulb's real state and flip it. Returns (ok, was, target)."""
    was = get_on_off(ip, timeout)
    target = 0 if was == 1 else 1   # unknown/off -> on
    ok = set_state(ip, target, timeout)
    return ok, was, target


def set_brightness(ip, level, timeout=3):
    """Turn the bulb on at the given brightness (1-100). Returns True on ack."""
    if level < 1:
        level = 1
    elif level > 100:
        level = 100
    try:
        r = query(ip, _SETB % int(level), timeout)
        return r["smartlife.iot.smartbulb.lightingservice"][
            "transition_light_state"]["err_code"] == 0
    except Exception:
        return False


def get_state(ip, timeout=3):
    """Return (on_off, brightness). on_off is 1/0/-1; brightness is the
    current level if on, else the stored default level."""
    try:
        r = query(ip, _INFO, timeout)
        ls = r["system"]["get_sysinfo"]["light_state"]
        on = ls["on_off"]
        if on:
            b = ls.get("brightness", 100)
        else:
            b = ls.get("dft_on_state", {}).get("brightness", 100)
        return on, b
    except Exception:
        return -1, -1
