import re, shutil, sys, zipfile

saved, bak = sys.argv[1], sys.argv[2]
zs, zb = zipfile.ZipFile(saved), zipfile.ZipFile(bak)
names_s = set(zs.namelist())
doc = zs.read("Document.xml").decode()
objs = re.findall(r'<Object type="[^"]*" name="([^"]*)"', doc.split("<ObjectData")[0])
gui = zb.read("GuiDocument.xml").decode()
vps = re.findall(r'<ViewProvider name="([^"]*)"', gui)
gone = [n for n in vps if n not in objs]
for n in gone:
    gui, k = re.subn(r'\s*<ViewProvider name="%s"[^>]*>.*?</ViewProvider>' % re.escape(n), "", gui, count=1, flags=re.S)
    assert k == 1, n
vps = re.findall(r'<ViewProvider name="([^"]*)"', gui)
gui = re.sub(r'<ViewProviderData Count="\d+"', '<ViewProviderData Count="%d"' % len(vps), gui)
missing = [n for n in objs if n not in vps]
entries = {it.filename: (it, zs.read(it.filename)) for it in zs.infolist()}
added = []
for it in zb.infolist():
    if it.filename == "GuiDocument.xml":
        entries[it.filename] = (it, gui.encode()); added.append(it.filename)
    elif it.filename not in names_s:
        entries[it.filename] = (it, zb.read(it.filename)); added.append(it.filename)
# FreeCAD reads the archive in one forward pass and skips any entry that comes before the one it last restored,
# so the entries must follow the order the files are referenced: Document.xml's, GuiDocument.xml, then its own.
order = ["Document.xml"] + re.findall(r'file="([^"]+)"', doc) + ["GuiDocument.xml"] + re.findall(r'file="([^"]+)"', gui)
seen = set(); names = []
for n in order + list(entries):
    if n in entries and n not in seen:
        seen.add(n); names.append(n)
tmp = saved + ".tmp"
zo = zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED)
for n in names:
    zo.writestr(entries[n][0], entries[n][1])
zo.close(); zs.close(); zb.close()
shutil.move(tmp, saved)
z = zipfile.ZipFile(saved)
print(f"objects {len(objs)} viewproviders {len(vps)} removed VPs {gone} objects without VP {missing} added entries {len(added)} testzip {z.testzip()}")
