"""Put the saved GUI back after FreeCADCmd saveAs, with elbow face colours.

FreeCAD reads the zip forward only. Geometry files stay in the order FreeCAD
wrote them, then GuiDocument.xml, then the appearance files in the order the
GUI xml asks for them.
"""
import json
import os
import re
import struct
import zipfile

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
GEOM = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/hand-dof-nongui.FCStd"
REPORT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbow_faces.json"
OUT = PATH + ".writing"


def consume(entries, refs):
    index = 0
    for entry in entries:
        cursor = index
        while cursor < len(refs) and refs[cursor] != entry:
            cursor += 1
        if cursor < len(refs):
            index = cursor + 1
    return index


def material_bytes(colors, template):
    out = struct.pack("<I", len(colors))
    for red, green, blue in colors:
        record = bytearray(template)
        record[4:8] = bytes((255, blue, green, red))
        out += bytes(record)
    out += b"\x00" * (len(colors) * 12)
    return out


def pad_material(data, faces):
    count = struct.unpack_from("<I", data)[0]
    if count == 1 or faces <= count:
        return data
    records = [data[4 + i * 24:4 + (i + 1) * 24] for i in range(count)]
    records.extend(records[:1] * (faces - count))
    out = struct.pack("<I", faces)
    out += b"".join(records)
    out += b"\x00" * (faces * 12)
    return out


def appearance_file(xml, object_name):
    start = xml.find(f'name="{object_name}"')
    if start < 0:
        return None
    match = re.search(
        r'Property name="ShapeAppearance".{0,220}?file="([^"]+)"',
        xml[start:start + 6000],
        re.S,
    )
    return match.group(1) if match else None


def main():
    report = json.load(open(REPORT, encoding="utf-8"))
    colors = []
    for group in report["faces"]:
        colors.extend([tuple(group["rgb"])] * group["faces"])
    with zipfile.ZipFile(GEOM) as geom, zipfile.ZipFile(PATH) as gui:
        template = gui.read("ShapeAppearance74")[4:28]
        if len(template) != 24:
            raise SystemExit("material template is not 24 bytes")
        guidoc = gui.read("GuiDocument.xml")
        text = guidoc.decode("utf-8", "replace")
        refs = re.findall(r'file="([^"]+)"', text)
        overrides = {
            "ShapeAppearance226": material_bytes(colors, template),
            "ShapeAppearance227": material_bytes(colors, template),
        }
        for object_name, faces in report["restore_faces"].items():
            filename = appearance_file(text, object_name)
            if not filename or filename not in gui.namelist():
                print(f"no appearance for {object_name}", flush=True)
                continue
            updated = pad_material(gui.read(filename), faces)
            if updated != gui.read(filename):
                overrides[filename] = updated
                print(f"padded {filename} for {object_name} to {faces} faces", flush=True)
        geom_names = [name for name in geom.namelist() if name != "GuiDocument.xml" and name not in refs]
        if geom_names[0] != "Document.xml":
            raise SystemExit(f"geometry zip starts with {geom_names[0]}")
        order = list(geom_names)
        order.append("GuiDocument.xml")
        order.extend(refs)
        already = set(order)
        leftovers = [name for name in gui.namelist() if name not in already and name not in geom_names]
        order.extend(leftovers)

        doc_refs = re.findall(r'file="([^"]+)"', geom.read("Document.xml").decode("utf-8", "replace"))
        got = consume(geom_names, doc_refs)
        gui_got = consume(refs, refs)
        print(f"document files {got}/{len(doc_refs)}  gui refs {gui_got}/{len(refs)}  leftovers {len(leftovers)}", flush=True)
        if got != len(doc_refs) or gui_got != len(refs):
            raise SystemExit("zip order would drop colours or geometry")

        if os.path.exists(OUT):
            os.remove(OUT)
        with zipfile.ZipFile(OUT, "w") as out:
            out.comment = b"FreeCAD Document"
            files = {
                name: geom.read(name) for name in geom_names
            }
            files["GuiDocument.xml"] = guidoc
            for name in refs:
                files.setdefault(name, overrides.get(name, gui.read(name)))
            for name, data in list(files.items()):
                if name in overrides:
                    files[name] = overrides[name]
            for name in leftovers:
                files[name] = gui.read(name)
            for name in order:
                out.writestr(name, files[name], compress_type=zipfile.ZIP_DEFLATED)
        print("wrote", OUT, os.path.getsize(OUT), flush=True)
    os.replace(OUT, PATH)
    print("REPLACED", PATH, flush=True)


main()
