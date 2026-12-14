import asyncio
import struct

from constants import MAX_FRAME_SIZE, SPEED_FAST, SPEED_SLOW


class Station:
    def __init__(self, hub, reader, writer):
        self.hub = hub
        self.reader = reader
        self.writer = writer
        peer = writer.get_extra_info("peername")
        self.name = "%s:%s" % (peer[0], peer[1]) if peer else "?"
        self.address = None
        self.last_traffic = 0.0
        self.waking = False
        self.speed = None

    def hears(self, speed):
        """Whether this station would hear a frame sent at the given speed.

        A station whose speed isn't known yet, since it hasn't sent anything
        or has only sent boot frames, hears everything so it can work out the
        speed of the cable.
        """
        if self.speed is None or speed not in (SPEED_FAST, SPEED_SLOW):
            return True
        return speed == self.speed

    def __str__(self):
        if self.address is None:
            return self.name
        return "Station 0x%02X" % self.address

    def send(self, frame):
        self.last_traffic = asyncio.get_running_loop().time()
        self.writer.write(struct.pack(">H", len(frame)) + frame)

    async def run(self):
        try:
            while True:
                header = await self.reader.readexactly(2)
                (length,) = struct.unpack(">H", header)
                if length == 0 or length > MAX_FRAME_SIZE:
                    self.hub.log("%s sent a bad length %d, disconnecting" % (self, length))
                    break
                frame = await self.reader.readexactly(length)
                self.last_traffic = asyncio.get_running_loop().time()
                if self.waking:
                    self.waking = False
                    self.hub.log("%s is awake" % self)
                self.hub.relay(self, frame)
                await self.writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            self.hub.remove(self)
