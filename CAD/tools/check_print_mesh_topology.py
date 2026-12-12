"""Check exact bed-oriented STL connectivity, edge topology and winding.

Complements the independent layer inspection; it does not certify material
strength, triangle self-intersection freedom or support-removal access.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import trimesh


def inspect(mesh):
    if not isinstance(mesh, trimesh.Trimesh) or not len(mesh.faces):
        raise ValueError('Expected a nonempty triangle mesh')
    edges = np.bincount(mesh.edges_unique_inverse, minlength=len(mesh.edges_unique))
    row = {'vertices': len(mesh.vertices), 'faces': len(mesh.faces),
           'components': len(mesh.split(only_watertight=False)),
           'open_edges': int(np.count_nonzero(edges == 1)),
           'nonmanifold_edges': int(np.count_nonzero(edges > 2)),
           'watertight': bool(mesh.is_watertight),
           'winding_consistent': bool(mesh.is_winding_consistent),
           'volume_mm3': float(mesh.volume), 'z_min_mm': float(mesh.bounds[0, 2]),
           'finite_vertices': bool(np.isfinite(mesh.vertices).all())}
    row['passed'] = (row['components'] == 1 and row['watertight'] and row['winding_consistent']
                     and not row['open_edges'] and not row['nonmanifold_edges']
                     and row['volume_mm3'] > 0 and abs(row['z_min_mm']) < .03
                     and row['finite_vertices'])
    return row


def self_test():
    cube = trimesh.creation.box(extents=[2, 2, 2]); cube.apply_translation([0, 0, 1])
    assert inspect(cube)['passed']
    other = cube.copy(); other.apply_translation([4, 0, 0])
    assert inspect(trimesh.util.concatenate([cube, other]))['components'] == 2
    assert not inspect(trimesh.util.concatenate([cube, other]))['passed']
    opened = cube.copy(); opened.update_faces(np.arange(len(opened.faces) - 1))
    assert inspect(opened)['open_edges'] and not inspect(opened)['passed']
    reversed_cube = cube.copy(); reversed_cube.invert()
    assert not inspect(reversed_cube)['passed']
    offbed = cube.copy(); offbed.apply_translation([0, 0, 2])
    assert not inspect(offbed)['passed']
    inconsistent = cube.copy(); inconsistent.faces[0] = inconsistent.faces[0][::-1]
    assert not inspect(inconsistent)['winding_consistent'] and not inspect(inconsistent)['passed']
    print('All 6 independent mesh topology regressions passed.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('meshes', nargs='*', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test(); return
    if not args.meshes or not args.output:
        parser.error('meshes and --output are required')
    report = {'trimesh': trimesh.__version__, 'parts': [],
              'checker_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    for path in args.meshes:
        row = {'file': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        try:
            row.update(inspect(trimesh.load_mesh(path, process=True)))
        except Exception as error:
            row.update(passed=False, error=str(error))
        report['parts'].append(row)
        print(path.name, 'PASS' if row['passed'] else 'FAIL', flush=True)
    report['passed'] = all(row['passed'] for row in report['parts'])
    report['scope'] = 'Exact mesh topology and bed position; excludes triangle self-intersections, strength and support access.'
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    if not report['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
