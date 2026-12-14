from constants import SPEED_BOOT, SPEED_FAST, SPEED_SLOW
from fcs import fcs_ok

SPEEDS = {SPEED_FAST: "FAST", SPEED_SLOW: "SLOW", SPEED_BOOT: "BOOT"}

def describe(frame):
    """Describe a Znet frame in a single line"""

    # Layout as decoded from the BIOS ZEND/ZEP drivers:
    #     dest | length (2 bytes, low first) | speed | 01 | src | port | type | data | FCS
    # ZEP types: 0 data, 1 echo request, 2 echo reply.
    # """

    body = frame[:-2]
    parts = ["dest=0x%02X" % body[0]] if body else []
    if len(body) >= 3:
        parts.append("len=0x%04X" % (body[1] | (body[2] << 8)))
    if len(body) >= 4:
        parts.append("speed=%s" % SPEEDS.get(body[3], "0x%02X?" % body[3]))
    if len(body) >= 8 and body[4] == 0x01:
        ztype = {0: "data", 1: "echo", 2: "echo-reply"}.get(body[7], "type%02X" % body[7])
        parts.append("src=0x%02X port=0x%02X %s" % (body[5], body[6], ztype))
        if body[6] == 0x05:
            parts.append("(boot)")
    parts.append("bytes=%d" % len(frame))
    parts.append("fcs=ok" if fcs_ok(frame) else "fcs=bad")
    return " ".join(parts)


def hexdump(data, indent="    "):
    """Dump a frame as hex"""
    lines = []
    for i in range(0, len(data), 16):
        chunk = data[i:i + 16]
        hex_decode = " ".join("%02X" % b for b in chunk)
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append("%s%04X  %-47s  %s" % (indent, i, hex_decode, text))
    return "\n".join(lines)
