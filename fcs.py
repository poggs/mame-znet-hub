from crc import Calculator, Crc16

calculator = Calculator(Crc16.X25, optimized=True)


def fcs_x25(data):
    """Calculate the CRC-16/X.25 checksum for a frame"""
    return calculator.checksum(data)


def fcs_ok(frame):
    """Check a frame's FCS"""
    if len(frame) < 3:
        return False
    return fcs_x25(frame[:-2]) == (frame[-2] | (frame[-1] << 8))
