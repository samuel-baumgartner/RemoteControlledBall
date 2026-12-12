"""Software pictures of the saved meshes. One gray, no face colors."""
import os
import struct

import numpy as np
from PIL import Image

OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"


def load(name):
    path = os.path.join(OUT, name + ".mesh")
    with open(path, "rb") as handle:
        points, facets = struct.unpack("<II", handle.read(8))
        xyz = np.frombuffer(handle.read(points * 12), dtype="<f4").reshape(points, 3)
        faces = np.frombuffer(handle.read(facets * 12), dtype="<u4").reshape(facets, 3)
    return xyz.astype(np.float64), faces


def render(meshes, direction, name, size=1100):
    direction = np.asarray(direction, dtype=np.float64)
    direction /= np.linalg.norm(direction)
    up = np.array([0.0, 0.0, 1.0])
    if abs(direction[2]) > 0.9:
        up = np.array([0.0, 1.0, 0.0])
    right = np.cross(up, direction)
    right /= np.linalg.norm(right)
    up = np.cross(direction, right)
    light = np.array([0.35, -0.55, 0.76])
    light /= np.linalg.norm(light)

    triangles = []
    for xyz, faces in meshes:
        tri = xyz[faces]
        triangles.append(tri)
    tri = np.concatenate(triangles, axis=0)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    length = np.linalg.norm(normal, axis=1)
    keep = length > 1e-8
    tri = tri[keep]
    normal = normal[keep] / length[keep, None]
    shade = np.clip(np.abs(normal @ light), 0.25, 1.0)
    color = (0.45 + 0.55 * shade)[:, None] * np.array([0.78, 0.78, 0.76])

    center = tri.reshape(-1, 3).mean(axis=0)
    local = tri - center
    x = local @ right
    y = local @ up
    z = local @ direction
    span = max(x.max() - x.min(), y.max() - y.min()) * 0.55
    scale = (size * 0.46) / span
    px = (size / 2 + x * scale).astype(np.int32)
    py = (size / 2 - y * scale).astype(np.int32)
    depth = z

    image = np.ones((size, size, 3), dtype=np.float32)
    zbuf = np.full((size, size), -1e9, dtype=np.float32)
    order = np.argsort(depth.mean(axis=1))
    for index in order:
        xs = px[index]
        ys = py[index]
        zs = depth[index]
        minx, maxx = int(xs.min()), int(xs.max())
        miny, maxy = int(ys.min()), int(ys.max())
        if maxx < 0 or maxy < 0 or minx >= size or miny >= size:
            continue
        minx = max(minx, 0)
        miny = max(miny, 0)
        maxx = min(maxx, size - 1)
        maxy = min(maxy, size - 1)
        if maxx - minx > 400 or maxy - miny > 400:
            continue
        area = ((xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0]))
        if abs(area) < 1:
            continue
        grid_x, grid_y = np.meshgrid(
            np.arange(minx, maxx + 1), np.arange(miny, maxy + 1)
        )
        w0 = (xs[1] - xs[0]) * (grid_y - ys[0]) - (ys[1] - ys[0]) * (grid_x - xs[0])
        w1 = (xs[2] - xs[1]) * (grid_y - ys[1]) - (ys[2] - ys[1]) * (grid_x - xs[1])
        w2 = (xs[0] - xs[2]) * (grid_y - ys[2]) - (ys[0] - ys[2]) * (grid_x - xs[2])
        if area < 0:
            mask = (w0 <= 0) & (w1 <= 0) & (w2 <= 0)
            bary = np.stack([-w1, -w2, -w0], axis=-1) / (-area)
        else:
            mask = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            bary = np.stack([w1, w2, w0], axis=-1) / area
        if not mask.any():
            continue
        zz = bary @ zs
        slot = zbuf[miny:maxy + 1, minx:maxx + 1]
        update = mask & (zz > slot)
        slot[update] = zz[update]
        image[miny:maxy + 1, minx:maxx + 1][update] = color[index]
    rgb = (np.clip(image, 0, 1) * 255).astype(np.uint8)
    path = os.path.join(OUT, name)
    Image.fromarray(rgb).save(path)
    print("wrote", path, flush=True)


def main():
    shell = [load("shell_both")]
    arms = shell + [load(name) for name in ("GArmR", "GArmL", "GArmLinkR", "GArmLinkL", "GElbowR", "GElbowL")]
    render(shell, (1.0, -0.85, 0.55), "shell_axon.png")
    render(shell, (0.0, -1.0, 0.0), "shell_front.png")
    render(shell, (1.0, 0.0, 0.0), "shell_side.png")
    render(arms, (1.0, -0.85, 0.55), "ball_axon.png")
    render(arms, (0.0, -1.0, 0.15), "ball_front.png")
    render(arms, (1.0, -0.15, 0.05), "ball_side.png")


main()
