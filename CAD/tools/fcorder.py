import zipfile, re, sys
def expected(z):
    doc = z.read("Document.xml").decode()
    gui = z.read("GuiDocument.xml").decode()
    app = re.findall(r'file="([^"]+)"', doc)
    g = re.findall(r'file="([^"]+)"', gui)
    return app + ["GuiDocument.xml"] + g
def simulate(z):
    fl = expected(z); names = z.namelist()
    it = 0; loaded = set()
    for n in names:
        jt = it
        while jt < len(fl) and fl[jt] != n: jt += 1
        if jt < len(fl):
            loaded.add(n); it = jt
    return [f for f in fl if f not in loaded]
if __name__ == "__main__":
    for f in sys.argv[1:]:
        z = zipfile.ZipFile(f); sk = simulate(z)
        print(f.split("/")[-1], "skipped", len(sk), "e.g.", sk[:6], "gui skipped", sum(1 for s in sk if not s.endswith((".brp", ".txt"))))
