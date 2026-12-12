"""Embed the valid OCCT full frame as native SolidCraft records."""
from merge import WORK, FRAME, write
from assembly import import_frame, limit

if __name__ == "__main__":
    limit(2350)
    archive = WORK / "frame-exact-native.sc"
    measurement = import_frame(WORK / "frame-753-after.step", "cadmpeg", archive)
    write(WORK / "frame-import.json", measurement)
