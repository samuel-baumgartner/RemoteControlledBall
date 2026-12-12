"""Incremental update of the saved drive-v3 model: rebuild only the bodies whose generator commands changed.
usage: make_update.py OLD_cmds.json NEW_cmds.json PREFIX out.json  -> prints changed bodies."""
import json, sys
old, new, PFX, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4]

def groups(cmds):
    G, pend, extra = {}, {}, []
    for c in cmds[1:]:                                   # [0] is the remove step of the v2 build
        p = c["params"]
        if c["command"] == "sketch.create":
            cur = p["name"]; pend[cur] = [c]
        elif c["command"] in ("sketch.insert_dxf", "sketch.finish"):
            pend[cur].append(c)
        elif c["command"] == "solid.extrude":
            b = p.get("body_name") or p["targets"][0]
            G.setdefault(b, []).extend(pend.pop(p["sketch"]) + [c])
        else:
            extra.append(c)
    return G, extra

Go, Xo = groups(old); Gn, Xn = groups(new)
assert json.dumps(Xo) == json.dumps(Xn), "non-extrude commands changed: handle by hand"
changed = [b for b in Gn if json.dumps(Gn[b]) != json.dumps(Go.get(b))]
removed = [b for b in Go if b not in Gn or b in changed]
print("rebuild:", changed); print("remove:", removed)
s = json.dumps([c for b in changed for c in Gn[b]]).replace('"V3_', '"' + PFX)
cmds = [dict(command="solid.remove", params=dict(bodies=removed))] + json.loads(s)
json.dump(dict(cmds=cmds, changed=changed, removed=removed), open(out, "w"))
