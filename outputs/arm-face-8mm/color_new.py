"""Give the new arm link and the balance mass a colour on a fresh open.

FreeCAD reads the zip forward. New appearance files go after GuiDocument.xml,
and each view gets its own files because a file is consumed once.
"""
import os
import shutil
import struct
import zipfile

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = PATH + ".writing"

# name, shape file, line file, point file, rgb
PARTS = (
    ("GArmLinkR", "ShapeAppearance900", "LineColorArray900", "PointColorArray900", (230, 170, 30)),
    ("GArmLinkL", "ShapeAppearance901", "LineColorArray901", "PointColorArray901", (230, 170, 30)),
    ("GHandMassR", "ShapeAppearance902", "LineColorArray902", "PointColorArray902", (176, 184, 192)),
    ("GHandMassL", "ShapeAppearance903", "LineColorArray903", "PointColorArray903", (176, 184, 192)),
)


def material(template, red, green, blue):
    record = bytearray(template)
    record[4:8] = bytes((255, blue, green, red))
    return struct.pack("<I", 1) + bytes(record) + (b"\x00" * 12)


def main():
    with zipfile.ZipFile(PATH) as source:
        text = source.read("GuiDocument.xml").decode("utf-8", "replace")
        if 'name="GArmLinkR"' in text and "ShapeAppearance900" in text:
            print("colours already present", flush=True)
            return
        start = text.find('<ViewProvider name="GArmR"')
        end = text.find("</ViewProvider>", start) + len("</ViewProvider>")
        block = text[start:end]
        template = source.read("ShapeAppearance198")[4:28]
        line = source.read("LineColorArray185")
        point = source.read("PointColorArray185")
        extra = {}
        inserts = []
        for name, shape_file, line_file, point_file, rgb in PARTS:
            cloned = block.replace('name="GArmR"', f'name="{name}"', 1)
            cloned = cloned.replace("LineColorArray185", line_file)
            cloned = cloned.replace("PointColorArray185", point_file)
            cloned = cloned.replace("ShapeAppearance198", shape_file)
            inserts.append(cloned)
            extra[shape_file] = material(template, *rgb)
            extra[line_file] = line
            extra[point_file] = point
        marker = "</ViewProviderData>"
        if marker not in text:
            raise SystemExit("no view provider list")
        text = text.replace(marker, "\n".join(inserts) + "\n" + marker, 1)
        names = source.namelist()
        if os.path.exists(OUT):
            os.remove(OUT)
        with zipfile.ZipFile(OUT, "w") as dest:
            dest.comment = b"FreeCAD Document"
            for name in names:
                data = text.encode("utf-8") if name == "GuiDocument.xml" else source.read(name)
                dest.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
            for name, data in extra.items():
                dest.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(OUT, PATH)
    print("coloured", PATH, os.path.getsize(PATH), flush=True)


main()
