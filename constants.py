MAX_FRAME_SIZE = 4096

# A dummy ZEP frame to send out so that the first device to boot can detect
# whether the emulated cable is running in FAST or SLOW mode when it's set
# to AUTO.  Otherwise, it will just hang :(
WAKE_FRAME = bytes.fromhex("FF0800FF017E0501")

# Number of seconds after which to probe a new station after it connects but
# doesn't send any frames
WAKE_INTERVAL = 5.0
