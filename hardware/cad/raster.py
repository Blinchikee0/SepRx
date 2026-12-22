"""Small z-buffer renderer for the CAD meshes (no OpenGL needed).

matplotlib's 3D axes sort whole triangles by depth, which breaks on long thin triangles. This
rasterises every triangle into a depth buffer instead, shades with two lights and draws feature
edges where the depth or the surface normal jumps.
"""
from __future__ import annotations

import numpy as np
from PIL import Image


def _camera(elev, azim):
    e, a = np.radians(elev), np.radians(azim)
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.99 else np.array([0.0, 1.0, 0.0])
    r = np.cross(up, d)
    r /= np.linalg.norm(r)
    u = np.cross(d, r)
    return r, u, d


def render_mesh(V, F, size=900, elev=28, azim=-55, color=(0.42, 0.58, 0.74), ss=2, margin=0.06,
                background=(1.0, 1.0, 1.0, 0.0)):
    """Return an RGBA uint8 image of the mesh (V: n x 3 vertices, F: m x 3 triangle indices).

    color is one RGB triple or an m x 3 array with a colour for every triangle.
    """
    r, u, d = _camera(elev, azim)
    P = np.c_[V @ r, V @ u, V @ d]
    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    W = size * ss
    lo, hi = P[:, :2].min(0), P[:, :2].max(0)
    span = (hi - lo).max() * (1 + 2 * margin)
    c = 0.5 * (lo + hi)
    X = (P[:, 0] - c[0]) / span * W + W / 2
    Y = W / 2 - (P[:, 1] - c[1]) / span * W
    Z = P[:, 2]

    zbuf = np.full((W, W), -np.inf)
    fid = np.full((W, W), -1, dtype=np.int64)
    visible = np.where(n @ d > 1e-9)[0]
    for k in visible:
        i0, i1, i2 = F[k]
        xs, ys = np.array([X[i0], X[i1], X[i2]]), np.array([Y[i0], Y[i1], Y[i2]])
        x0, x1 = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), W - 1)
        y0, y1 = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), W - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-12:
            continue
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any():
            continue
        z = w0 * Z[i0] + w1 * Z[i1] + w2 * Z[i2]
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        hit = inside & (z > sub)
        sub[hit] = z[hit]
        fid[y0:y1 + 1, x0:x1 + 1][hit] = k

    mask = fid >= 0
    N = np.zeros((W, W, 3))
    N[mask] = n[fid[mask]]
    key = np.array([0.35, -0.45, 0.82])
    key /= np.linalg.norm(key)
    fill = np.array([-0.6, 0.3, 0.4])
    fill /= np.linalg.norm(fill)
    diff = 0.62 * np.clip(N @ key, 0, 1) + 0.18 * np.clip(N @ fill, 0, 1)
    h = key + d
    h /= np.linalg.norm(h)
    spec = 0.18 * np.clip(N @ h, 0, 1) ** 30
    shade = 0.32 + diff
    color = np.asarray(color, dtype=float)
    base = color[np.maximum(fid, 0)] if color.ndim == 2 else color
    rgb = np.clip(shade[..., None] * base + spec[..., None], 0, 1)

    # feature edges: silhouette, depth steps and creases between neighbouring pixels
    edge = np.zeros((W, W), bool)
    depth_tol = 0.004 * (Z.max() - Z.min() + 1e-9) * 3
    for dy, dx in ((0, 1), (1, 0)):
        a_m, b_m = mask[: W - dy, : W - dx], mask[dy:, dx:]
        a_z, b_z = zbuf[: W - dy, : W - dx], zbuf[dy:, dx:]
        a_n, b_n = N[: W - dy, : W - dx], N[dy:, dx:]
        crease = (a_n * b_n).sum(-1) < np.cos(np.radians(28))
        both = a_m & b_m
        step = np.abs(np.where(both, a_z, 0) - np.where(both, b_z, 0)) > depth_tol
        e = (a_m != b_m) | (both & (crease | step))
        edge[: W - dy, : W - dx] |= e
    edge_rgb = np.array([0.13, 0.17, 0.22])
    rgb[edge] = edge_rgb

    img = np.zeros((W, W, 4))
    img[..., :3] = background[:3]
    img[..., 3] = background[3]
    img[mask, :3] = rgb[mask]
    img[mask | edge, 3] = 1.0
    img[edge, :3] = edge_rgb
    out = Image.fromarray((img * 255).astype(np.uint8), "RGBA")
    if ss > 1:
        out = out.resize((size, size), Image.LANCZOS)
    return np.asarray(out)


def crop(img, pad=8):
    a = img[..., 3] > 0
    if not a.any():
        return img
    ys, xs = np.where(a)
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, img.shape[0] - 1)
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, img.shape[1] - 1)
    return img[y0:y1 + 1, x0:x1 + 1]
