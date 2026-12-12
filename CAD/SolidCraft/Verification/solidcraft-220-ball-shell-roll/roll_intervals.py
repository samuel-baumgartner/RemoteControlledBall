"""Check full relative ShellRoll travel with exact samples and chord bounds."""

from collections import deque
from math import hypot, isfinite, radians, sin
from pathlib import Path
import sys


def certify_turn(sample, radius_mm, *, max_samples=4096):
    """Use guarded sample distances to cover a full turn or record what is open.

    The sample callback returns a report and an optional exact common solid.
    A report of separated must supply a conservative distance after guards.
    The moving operand must rotate rigidly about a fixed axis. Its maximum
    radius bounds the travel of every point across a cell.
    """
    if not isfinite(radius_mm) or radius_mm < 0 or max_samples < 1:
        raise ValueError("invalid radius or sample budget")
    todo = deque((float(a), float(a + 30)) for a in range(0, 360, 30))
    certified, unresolved, stations = [], [], []
    while todo and len(stations) < max_samples:
        lo, hi = todo.popleft()
        angle = (lo + hi) / 2
        report, common = sample(angle)
        stations.append({"ShellRoll_deg": angle, **report})
        if common is not None:
            return {
                "kind": "moving_positive_overlap", "witness": stations[-1],
                "stations": stations,
            }, common

        lower = report.get("gap_floor_mm", 0.) if report["kind"] == "separated" else 0.
        # A point at radius r moves at most this chord from the midpoint.
        # Subtract a small numerical allowance as well as the sample guards.
        loss = 2 * radius_mm * sin(radians(hi - lo) / 4) + 1e-8
        if isfinite(lower) and lower > loss:
            certified.append({"range_deg": [lo, hi], "gap_floor_mm": lower - loss})
        elif hi - lo <= .002:
            unresolved.append({"range_deg": [lo, hi], "reason": report["kind"]})
        else:
            todo.extend(((lo, angle), (angle, hi)))
    unresolved.extend({"range_deg": [lo, hi], "reason": "sample_budget"} for lo, hi in todo)
    cells = sorted(tuple(r["range_deg"]) for r in certified + unresolved)
    assert cells[0][0] == 0. and cells[-1][1] == 360.
    assert all(a[1] == b[0] for a, b in zip(cells, cells[1:]))
    return {
        "kind": "open_shell" if unresolved else "continuous_shell_clear",
        "certified": sorted(certified, key=lambda row: row["range_deg"]),
        "unresolved": sorted(unresolved, key=lambda row: row["range_deg"]),
        "stations": stations,
    }, None


def bind_archive(archive, expected_sha):
    """Select the delivered archive before loading the shared geometry tools."""
    source_dir = Path(__file__).resolve().parents[1] / "solidcraft-220-ball-installed-fit"
    sys.path.insert(0, str(source_dir))
    import current

    archive = archive.resolve(strict=True)
    if current.digest(archive) != expected_sha:
        raise ValueError(f"saved archive checksum mismatch: {archive}")
    current.MODEL = archive
    return current


def bind_pair(current, tag, pair_id):
    """Verify the operand identities and the entire relative motion law."""
    scopes = current.read(current.OWN / "receipts/shell-scopes.json")["tasks"]
    scope = next(task for task in scopes if task["tag"] == tag)
    pair = next(row for row in scope["pairs"] if row["pair_id"] == pair_id)["pair"]
    shell, peer = sorted(pair, key=lambda name: name not in current.SHELLS)
    assert shell in current.SHELLS and peer not in current.SHELLS
    doc = current.mode_doc()
    operands = current.live(doc)
    features = sorted(operands[name]["id"] for name in pair)
    assert ":".join(map(str, features)) == pair_id
    drives, nonlinear, unsupported = current.law(doc)
    assert all(name not in nonlinear and name not in unsupported for name in pair)
    shell_moves, peer_moves = current.reduced(drives.get(shell, ()), drives.get(peer, ()))
    assert len(shell_moves) == 1 and not peer_moves
    _, origin, axis, coeff = shell_moves[0]
    assert origin == (0., 0., 0.) and axis == (1., 0., 0.)
    assert dict(zip(current.CONTROLS, coeff, strict=True)) == {
        command: int(command == "ShellRoll") for command in current.CONTROLS
    }
    return shell, peer


def prepare(archive, sha, tag, pair_id):
    current = bind_archive(archive, sha)
    pair = bind_pair(current, tag, pair_id)
    from export_operands import export

    export(tag, pair)


def run(archive, sha, tag, pair_id, destination):
    """Run against fresh neutral exports from the pinned delivered archive."""
    current = bind_archive(archive, sha)
    shell, peer = bind_pair(current, tag, pair_id)
    from geometry_check import Part, V, bounds, compact_exact, shape
    from shell_fit import GUARD_TOTAL

    export_receipt = current.WORK / f"{tag}.json"
    native = current.read(export_receipt)
    assert native["model_sha256"] == sha and native["mode"] == "Operating"
    assert native["change"] is None and native["home"] == native["posed"]
    assert set(native["names"]) == {shell, peer}

    try:
        fixed, stock = shape(tag, shell), shape(tag, peer)
        lo, hi = bounds(stock)
        radius = hypot(max(abs(lo[1]), abs(hi[1])), max(abs(lo[2]), abs(hi[2])))

        def sample(angle):
            moved = stock.copy()
            moved.rotate(V(0, 0, 0), V(1, 0, 0), -angle)
            report, common = compact_exact(fixed, moved)
            if report["kind"] == "separated":
                # The exact common/crop test has already excluded containment.
                # Whole-solid distance can extend the crop's capped lower bound.
                raw = float(fixed.distToShape(moved)[0])
                if isfinite(raw) and raw - GUARD_TOTAL > report["gap_floor_mm"]:
                    report.update(gap_floor_mm=raw - GUARD_TOTAL,
                                  method="whole-solid distance after exact separation")
            return report, common

        result, common = certify_turn(sample, radius)
        if common is not None:
            common.rotate(V(0, 0, 0), V(1, 0, 0), result["witness"]["ShellRoll_deg"])
            witness = destination.with_suffix(".brep")
            common.exportBrep(str(witness))
            result["geometry"] = witness.name
            result["witness"]["world_bounds_mm"] = bounds(common)
        result["peer_radius_upper_mm"] = radius
    except (AssertionError, RuntimeError, Part.OCCError, OSError, ValueError) as error:
        result = {"kind": "open_exact_kernel", "reason": str(error)}

    current.write(destination, {
        "archive_sha256": sha, "native_export_sha256": current.digest(export_receipt),
        "scope": tag, "pair_id": pair_id, "pair": [shell, peer],
        "domain_deg": [0, 360], **result,
    })


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("scope")
    parser.add_argument("pair_id")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--prepare", action="store_true")
    action.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.archive, args.sha256, args.scope, args.pair_id)
    else:
        run(args.archive, args.sha256, args.scope, args.pair_id, args.output)
