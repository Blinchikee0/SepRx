"""Build all SepRx CAD outputs:  STL (print-ready), engineering drawings (PNG + one PDF), 3-D renders.

    python hardware/cad/build.py            # everything, also the PDF with all drawings
    python hardware/cad/build.py optode_holder patch_base
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seprx_cad as cad  # noqa: E402
from raster import crop, render_mesh  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Polygon as MplPolygon  # noqa: E402

STL = HERE / "stl"
DRW = HERE / "drawings"
RND = HERE / "renders"


# helpers
def polys_of(cs):
    return [np.asarray(p) for p in cs.to_polygons()]


def draw_cs(ax, cs, fill="#dfe6ee", edge="#1b2631", lw=0.8, ls="-"):
    for p in polys_of(cs):
        if fill:
            ax.add_patch(MplPolygon(p, closed=True, facecolor=fill, edgecolor="none"))
    for p in polys_of(cs):
        q = np.vstack([p, p[:1]])
        ax.plot(q[:, 0], q[:, 1], color=edge, lw=lw, ls=ls)


def view(m, which):
    """Return a CrossSection: silhouette of the part seen from `which`."""
    if which == "top":
        return m.project()
    if which == "front":       # looking along +Y: X horizontal, Z vertical  (y' = z)
        return m.rotate((-90, 0, 0)).project()
    if which == "side":        # looking along -X: Y horizontal, Z vertical
        return m.rotate((0, 0, -90)).rotate((-90, 0, 0)).project()
    raise ValueError(which)


def section(m, which, at):
    if which == "top":
        return m.slice(at)
    if which == "front":       # plane y = at
        return m.translate((0, -at, 0)).rotate((-90, 0, 0)).slice(0.0)
    raise ValueError(which)


def dim(ax, p1, p2, off, text, horizontal=True, color="#c0392b"):
    (x1, y1), (x2, y2) = p1, p2
    if horizontal:
        y = y1 + off
        ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<->", color=color, lw=0.8))
        ax.plot([x1, x1], [y1, y], color=color, lw=0.4)
        ax.plot([x2, x2], [y2, y], color=color, lw=0.4)
        ax.text((x1 + x2) / 2, y, text, color=color, fontsize=7, ha="center", va="bottom",
                bbox=dict(fc="white", ec="none", pad=0.5))
    else:
        x = x1 + off
        ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<->", color=color, lw=0.8))
        ax.plot([x1, x], [y1, y1], color=color, lw=0.4)
        ax.plot([x2, x], [y2, y2], color=color, lw=0.4)
        ax.text(x, (y1 + y2) / 2, text, color=color, fontsize=7, ha="left", va="center", rotation=90,
                bbox=dict(fc="white", ec="none", pad=0.5))


def bbox2(cs):
    b = cs.bounds()
    return b  # (xmin, ymin, xmax, ymax)


def drawing(name, m, meta, pdf=None):
    fig = plt.figure(figsize=(16.54, 11.69))   # A3 landscape
    gs = fig.add_gridspec(2, 3, height_ratios=[1.2, 1], width_ratios=[1.25, 1, 1], hspace=0.22, wspace=0.15,
                          left=0.04, right=0.98, top=0.93, bottom=0.2)
    ax_top = fig.add_subplot(gs[0, 0])
    ax_sec = fig.add_subplot(gs[0, 1])
    ax_iso = fig.add_subplot(gs[0, 2])
    ax_front = fig.add_subplot(gs[1, 0])
    ax_side = fig.add_subplot(gs[1, 1])
    ax_iso2 = fig.add_subplot(gs[1, 2])

    bb = m.bounding_box()
    sx, sy, sz = bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]
    # top view + internal outlines at mid height
    top = view(m, "top")
    draw_cs(ax_top, top)
    z_sec = meta.get("sections", {}).get("top", bb[2] + 0.5 * sz)
    draw_cs(ax_top, section(m, "top", z_sec), fill=None, edge="#2e86c1", lw=0.7, ls="--")
    b = bbox2(top)
    dim(ax_top, (b[0], b[3]), (b[2], b[3]), 0.08 * max(sx, sy) + 2, f"{sx:.1f}")
    dim(ax_top, (b[2], b[1]), (b[2], b[3]), 0.05 * max(sx, sy) + 2, f"{sy:.1f}", horizontal=False)
    for v, p1, p2, off, txt in meta.get("dims", []):
        if v == "top":
            dim(ax_top, p1, p2, off, txt, color="#7d3c98")
    ax_top.set_title(f"TOP (silhouette) + section z = {z_sec:.1f} (dashed)", fontsize=9)

    fr = view(m, "front")
    draw_cs(ax_front, fr)
    b = bbox2(fr)
    dim(ax_front, (b[2], b[1]), (b[2], b[3]), 0.05 * max(sx, sz) + 2, f"{sz:.1f}", horizontal=False)
    ax_front.set_title("FRONT (looking +Y)", fontsize=9)

    sd = view(m, "side")
    draw_cs(ax_side, sd)
    ax_side.set_title("SIDE (looking -X)", fontsize=9)

    y_sec = meta.get("sections", {}).get("front", None)
    if y_sec is not None:
        draw_cs(ax_sec, section(m, "front", y_sec), fill="#f5cba7", edge="#1b2631")
        ax_sec.set_title(f"SECTION A-A  (plane y = {y_sec:.1f})", fontsize=9)
    else:
        draw_cs(ax_sec, section(m, "top", z_sec), fill="#d6eaf8")
        ax_sec.set_title(f"SECTION at z = {z_sec:.1f}", fontsize=9)

    for a in (ax_top, ax_front, ax_side, ax_sec):
        a.set_aspect("equal")
        a.autoscale_view()
        a.margins(0.12)
        a.tick_params(labelsize=6)
        a.grid(alpha=0.15)

    render_into(ax_iso, m)
    ax_iso.set_title("ISO (top)", fontsize=9)
    render_into(ax_iso2, m, elev=-35, azim=-125)
    ax_iso2.set_title("ISO (underside)", fontsize=9)

    fig.suptitle(f"SepRx  |  {meta['title']}", fontsize=14, fontweight="bold", x=0.04, ha="left")
    notes = "\n".join(f"• {n}" for n in meta.get("notes", []))
    fig.text(0.04, 0.17, f"Material: {meta.get('material', '')}", fontsize=9, va="top", fontweight="bold")
    fig.text(0.04, 0.15, notes, fontsize=8.5, va="top")
    fig.text(0.72, 0.15, f"Part: {name}\nUnits: mm   Scale: n.t.s.\nEnvelope: {sx:.1f} x {sy:.1f} x {sz:.1f}\n"
                         f"Volume: {m.volume() / 1000:.1f} cm³\nRev: 0.1 (concept)   Generator: hardware/cad/build.py\n"
                         "NOT A MEDICAL DEVICE - research prototype",
             fontsize=8.5, va="top", family="monospace",
             bbox=dict(boxstyle="square", fc="#fbfcfc", ec="#1b2631"))
    out = DRW / f"{name}.png"
    fig.savefig(out, dpi=110)
    if pdf is not None:
        pdf.savefig(fig)
    plt.close(fig)
    return out


def shaded(m, elev=28, azim=-55, size=900, color=(0.42, 0.58, 0.74)):
    mesh = m.to_mesh()
    V = np.asarray(mesh.vert_properties)[:, :3]
    F = np.asarray(mesh.tri_verts)
    return crop(render_mesh(V, F, size=size, elev=elev, azim=azim, color=color))


def render_into(ax, m, elev=28, azim=-55):
    ax.imshow(shaded(m, elev, azim, size=700))
    ax.set_axis_off()


def render(name, m):
    plt.imsave(RND / f"{name}.png", shaded(m))


def main(names):
    for d in (STL, DRW, RND):
        d.mkdir(exist_ok=True)
    pdf = None if names else PdfPages(DRW / "SepRx_drawings.pdf", metadata={"CreationDate": None})      # only a full build has every page
    for n in names or list(cad.PARTS):
        m, meta = cad.PARTS[n]()
        if n != "reader_layout":
            cad.write_stl(m, STL / f"{n}.stl")
        drawing(n, m, meta, pdf)
        render(n, m)
        print(f"built {n}")
    if pdf:
        pdf.close()


if __name__ == "__main__":
    main(sys.argv[1:])
