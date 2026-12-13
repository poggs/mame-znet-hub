import asyncio
import struct

from constants import MAX_FRAME_SIZE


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
