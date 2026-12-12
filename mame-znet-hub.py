#!/usr/bin/env python3
"""
mame-znet-hub.py - a relay hub for RM Nimbus Znet support in MAME

To run:

  python mame-znet-hub.py --port 9999

Each emulated Nimbus connects to the hub over an unencrypted TCP connection,
sending its station address (01h - FFh).  MAME sends every SDLC frame to the
hub, which forwards it to all stations by default.  Any station receiving a
frame not addressed to it will simply discard it.

Passing '--switch' will make the hub act as a switch, sending non-broadcast
frames to a connection, whilst still sending broadcasts to every connection.

MAME will reconnect to the hub when it requires to send a frame, so the
script can be restarted at any time without having to reset stations.
"""

import argparse
import asyncio

from hub import Hub


def main():
    p = argparse.ArgumentParser(description="Relay hub for MAME RM Nimbus Z-Net")
    p.add_argument("--host", default="0.0.0.0", help="address to listen on (default all)")
    p.add_argument("--port", type=int, default=2323, help="TCP port (default 2323)")
    p.add_argument("--switch", action="store_true",
                   help="act as a switch, delivering frames only to their addressed station")
    p.add_argument("--echo", action="store_true", help="also send each frame back to its sender")
    p.add_argument("--drop-bad", action="store_true", help="drop frames with a bad FCS")
    p.add_argument("--hexdump", action="store_true", help="log the bytes of every frame")
    p.add_argument("--log", help="append the log to this file")
    p.add_argument("--quiet", action="store_true", help="don't log to the console")
    args = p.parse_args()
    try:
        asyncio.run(Hub(args).serve())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
