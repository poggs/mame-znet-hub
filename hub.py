import asyncio
import datetime

from decoder import SPEEDS, describe, hexdump
from constants import SPEED_FAST, SPEED_SLOW, WAKE_FRAME
from fcs import fcs_ok, fcs_x25
from station import Station


class Hub:
    def __init__(self, args):
        self.args = args
        self.stations = []
        self.logfile = open(args.log, "a") if args.log else None
        body = bytes.fromhex(args.wake_frame) if args.wake_frame else WAKE_FRAME
        fcs = fcs_x25(body)
        self.wake_frame = body + bytes([fcs & 0xFF, fcs >> 8])

    def log(self, text):
        line = "%s %s" % (datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3], text)
        if not self.args.quiet:
            print(line, flush=True)
        if self.logfile:
            self.logfile.write(line + "\n")
            self.logfile.flush()

    def remove(self, station):
        if station in self.stations:
            self.stations.remove(station)
            self.log("%s disconnected, %d stations connected" % (station, len(self.stations)))
        try:
            station.writer.close()
        except Exception:
            pass

    def relay(self, sender, frame):
        # learn the sender's station address from the ZEP source byte
        if len(frame) >= 8 and frame[4] == 0x01 and fcs_ok(frame):
            if sender.address != frame[5]:
                sender.address = frame[5]
                self.log("Learned station %02X from %s" % (sender.address, sender.name))

        # Learn the station's speed from the speed value in the last frame
        # and if it's BOOT, then don't record anything
        speed = frame[3] if len(frame) >= 4 else None
        if speed is not None:
            new_speed = speed if speed in (SPEED_FAST, SPEED_SLOW) else None
            if sender.speed != new_speed:
                sender.speed = new_speed
                self.log("%s observed-speed=%s" % (sender, SPEEDS[new_speed] if new_speed else "unknown"))

        if self.args.drop_bad and not fcs_ok(frame):
            self.log("%s -> dropped: %s" % (sender, describe(frame)))
            return

        targets = [s for s in self.stations if s is not sender or self.args.echo]
        if self.args.switch and frame:
            known = [s for s in targets if s.address == frame[0]]
            if known:
                targets = known

        if not self.args.any_speed:
            heard = [s for s in targets if s.hears(speed)]
            targets = heard

        self.log("%s -> %d: %s" % (sender, len(targets), describe(frame)))
        if self.args.hexdump:
            self.log("\n" + hexdump(frame))

        for station in targets:
            station.send(frame)

    async def wake(self):
        """Send the wake frame to each station that has been quiet for a while.

        A station set to AUTO listens to traffic before transmitting so that it
        can choose FAST or SLOW mode.  On a real cable, there's probably always
        some traffic - but through an emulated hub or switch, there is none.

        This is a particular problem for the NET 3 NETBIOS emulator, which will
        stop the server booting until it sees somsething.
        """
        interval = self.args.wake
        loop = asyncio.get_running_loop()
        while True:
            await asyncio.sleep(min(interval, 1.0))
            now = loop.time()
            for station in list(self.stations):
                if now - station.last_traffic < interval:
                    continue
                if not station.waking:
                    station.waking = True
                    self.log("%s is quiet, sending wake frames" % station)
                station.send(self.wake_frame)
                try:
                    await station.writer.drain()
                except ConnectionError:
                    pass

    async def connected(self, reader, writer):
        station = Station(self, reader, writer)
        station.last_traffic = asyncio.get_running_loop().time()
        self.stations.append(station)
        self.log("New connection from %s, %d connected" % (station, len(self.stations)))
        await station.run()

    async def serve(self):
        server = await asyncio.start_server(self.connected, self.args.host, self.args.port)
        addrs = ", ".join(str(s.getsockname()) for s in server.sockets)
        self.log("Znet hub listening on %s" % addrs)
        if self.args.wake:
            self.log("Waking stations quiet for %g s with: %s" % (self.args.wake, describe(self.wake_frame)))
            asyncio.ensure_future(self.wake())
        async with server:
            await server.serve_forever()
