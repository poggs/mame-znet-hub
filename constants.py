MAX_FRAME_SIZE = 4096

# Byte 3 of each frame reflects the speed it's sent at on the wire
SPEED_FAST = 0xFD
SPEED_SLOW = 0xFE
SPEED_BOOT = 0xFF

# A dummy ZEP frame to send out so that the first device to boot can detect
# whether the emulated cable is running in FAST or SLOW mode when it's set
# to AUTO.  Otherwise, it will just hang :(
WAKE_FRAME = bytes.fromhex("FF0800FF017E0501")

# Number of seconds after which to probe a new station after it connects but
# doesn't send any frames
WAKE_INTERVAL = 5.0
