"""Load fidelity-checked neutral geometry and make guarded local solid queries."""
from functools import lru_cache
from math import dist
from zipfile import ZipFile

from current import FRAME, MODEL, OLD, SHELLS, WORK, digest, live, mode_doc, read
from exact_left import LeftShapes, Part, V, bounds, box, volume

PAD = .05
MIN_COMMON = 2e-6


def verify(shape, row, name):
    assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1, name
    assert abs(volume(shape)-row["volume_mm3"]) < max(.02,volume(shape)*.0006), name
    assert dist(tuple(shape.Solids[0].CenterOfMass),row["center_of_mass"]) < .004, name
    assert all(abs(x-y)<.004 for key,r in zip(("min","max"),bounds(shape),strict=True)
               for x,y in zip(r,row["bbox"][key],strict=True)), name
    return shape


@lru_cache
def frame():
    return LeftShapes(MODEL)[FRAME]


@lru_cache
def right_shell():
    from shell import FC, MODEL as LEGACY, RIGHT, recover
    f = live(mode_doc())[RIGHT]
    witness = read(OLD/"receipts/03-shell-fidelity.json")
    assert digest(FC) == witness["source"]["source_sha256"]
    with ZipFile(MODEL) as new, ZipFile(LEGACY) as old:
        assert new.read(f["step_blob"]) == old.read(witness["blob"])
    if not (WORK/f"{RIGHT}.brep").is_file():
        recover()
    return Part.read(str(WORK/f"{RIGHT}.brep"))


@lru_cache(maxsize=130)
def shape(tag,n):
    expected = read(WORK/f"{tag}.json")["posed"][n]
    if n == FRAME:
        return verify(frame(),expected,n)
    if n == SHELLS[1]:
        return verify(right_shell(),expected,n)
    if n == "InstalledPiece140":
        # The fresh native transfer of GArmL is invalid in OCCT. The actual
        # saved import is a valid exact STEP with no fixed placement offset.
        from hashlib import sha256
        from current import canonical, law, norm
        d=mode_doc()
        drives,_,_=law(d)
        f=live(d)[n]
        archived=read(OLD/"receipts/01-inventory.json")["bodies"][n]
        assert f["step_blob"] in archived["blobs"]
        assert canonical(norm(d,n,drives[n],False)) == archived["installed_pose_recipe_sha256"]
        with ZipFile(MODEL) as z:
            raw=z.read(f["step_blob"])
        assert sha256(raw).hexdigest() == f["step_blob"].split("/")[-1].split(".")[0]
        path=WORK/tag/f"embedded-{n}.step"
        path.write_bytes(raw)
        return verify(Part.read(str(path)),expected,n)
    return verify(Part.read(str(WORK/tag/f"{n}.step")),expected,n)


def translate(s,delta):
    q=s.copy()
    q.translate(V(*delta))
    return q


def scalar_box(lo,hi,pad=0.):
    return box([v-pad for v in lo],[v+pad for v in hi])


def common(a,b):
    c = a.common(b)
    assert c.isNull() or c.isValid()
    return c


def compact_exact(a,b):
    ba,bb=bounds(a),bounds(b)
    gap=max(max(x-v,u-y) for x,y,u,v in zip(*ba,*bb,strict=True))
    if gap > PAD:
        return {"kind":"separated","gap_floor_mm":gap-PAD,"method":"exact disjoint axis bounds"},None
    lo=[max(x,y) for x,y in zip(ba[0],bb[0],strict=True)]
    hi=[min(x,y) for x,y in zip(ba[1],bb[1],strict=True)]
    crop=scalar_box(lo,hi,PAD)
    # Any solid intersection and every distance below PAD lies within the crop.
    aa = common(a,crop) if any(x<l-PAD or y>h+PAD for x,y,l,h in zip(*ba,lo,hi,strict=True)) else a
    bb = common(b,crop) if any(x<l-PAD or y>h+PAD for x,y,l,h in zip(*bb,lo,hi,strict=True)) else b
    evidence={"method":"exact padded common and distance","crop_bounds_mm":bounds(crop)}
    if not aa.Solids or not bb.Solids:
        return {**evidence,"kind":"separated","gap_floor_mm":PAD-.012},None
    c=common(aa,bb)
    v=volume(c)
    if v > MIN_COMMON:
        return {**evidence,"kind":"positive_overlap","overlap_mm3":v,"bounds_mm":bounds(c)},c
    if v > 2e-8:
        return {**evidence,"kind":"subthreshold_overlap","overlap_mm3":v},None
    gap=aa.distToShape(bb)[0]
    if gap > .012:
        return {**evidence,"kind":"separated","gap_floor_mm":min(gap,PAD)-.012,
                "gap_raw_mm":gap},None
    return {**evidence,"kind":"nominal_contact" if gap<1e-7 else "open_under_guard",
            "common_mm3":v,"gap_raw_mm":gap},None
