import asyncio
import datetime

from decoder import describe, hexdump
from fcs import fcs_ok
from station import Station


class Hub:
    def __init__(self, args):
        self.args = args
        self.stations = []
        self.logfile = open(args.log, "a") if args.log else None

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
            self.log("Station %s disconnected, %d stations connected" % (station, len(self.stations)))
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

        if self.args.drop_bad and not fcs_ok(frame):
            self.log("%s -> dropped: %s" % (sender, describe(frame)))
            return

        targets = [s for s in self.stations if s is not sender or self.args.echo]
        if self.args.switch and frame:
            known = [s for s in targets if s.address == frame[0]]
            if known:
                targets = known

        self.log("%s -> %d: %s" % (sender, len(targets), describe(frame)))
        if self.args.hexdump:
            self.log("\n" + hexdump(frame))

        for station in targets:
            station.send(frame)

    async def connected(self, reader, writer):
        station = Station(self, reader, writer)
        self.stations.append(station)
        self.log("New connection from %s, %d connected" % (station, len(self.stations)))
        await station.run()

    async def serve(self):
        server = await asyncio.start_server(self.connected, self.args.host, self.args.port)
        addrs = ", ".join(str(s.getsockname()) for s in server.sockets)
        self.log("Znet hub listening on %s" % addrs)
        async with server:
            await server.serve_forever()
