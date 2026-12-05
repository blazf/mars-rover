"""Fit check and preview renders for truck2.py.

    .venv-cad/bin/python hardware/truck2/check2.py    # prints clashes, writes truck2-preview.png, truck2-hero.png
"""

import math
import sys

import truck2 as t
from truck2 import HERE, box
from boards import BREAKOUT, DRIVER


def envelopes():
    drv_z0 = t.FLOOR + t.DRV_SO
    drv = box(t.DRV_CX - DRIVER.w / 2, t.DRV_CX + DRIVER.w / 2, -DRIVER.h / 2, DRIVER.h / 2,
              drv_z0, drv_z0 + DRIVER.height)
    bz0 = t.CAB_Z0 + t.FLOOR + t.BRK_SO
    brk = box(t.CAB_CX - BREAKOUT.w / 2, t.CAB_CX + BREAKOUT.w / 2, -BREAKOUT.h / 2, BREAKOUT.h / 2,
              bz0, bz0 + BREAKOUT.height)
    fz = t.CAB_Z0 + t.LEDGE_Z + t.SEAT_T + t.STUD_H          # seated on the studs, ~30 mm tall
    figs = [box(6, 22, y - 10, y + 10, fz, fz + 30) for y in (-17, 17)]
    env = {"driver": drv, "breakout": brk, "fig1": figs[0], "fig2": figs[1]}
    env.update(rover())
    return env


def rover():
    """The measured rover: deck plate and the six wheels, at rest and pushed fully up."""
    out = {"deck": box(t.DECK_CX - t.DECK_L / 2, t.DECK_CX + t.DECK_L / 2, -t.DECK_HW, t.DECK_HW, -3, 0)}
    lift = t.WHEEL_UP - t.WHEEL_TOP
    for sd in (-1, 1):
        for i, ax in enumerate(t.AXLES_X):
            for tag, dz in (("rest", 0.0), ("up", lift)):
                out[f"wheel{sd:+d}{i}{tag}"] = t.ycyl(ax, t.AXLE_Z + dz, sd * t.WHEEL_IN, sd * t.WHEEL_OUT, t.WHEEL_D)
    return out


def clash(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


def main():
    built = t.build_all()
    bad = 0
    for n, part in built.items():
        k = len(part.solids().vals())
        if k != 1 and n not in t.MULTI_SOLID:
            print(f"!! {n} is {k} separate pieces")
            bad += 1
    pos = {n: s for n, s in built.items() if n not in t.LOOSE}
    names = list(pos)
    bbs = {n: pos[n].val().BoundingBox() for n in names}

    def near(a, b):
        A, B = bbs[a], bbs[b]
        return not (A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin
                    or A.zmax < B.zmin or B.zmax < A.zmin)

    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if near(a, b):
                v = clash(pos[a], pos[b])
                if v > 0.5:
                    print(f"!! {a} hits {b}: {v:.1f} mm³")
                    bad += 1
    env = envelopes()
    for e, eb in env.items():
        for n in names:
            if e == "deck" and not n.startswith(("mount", "body", "fender")):
                continue
            v = clash(eb, pos[n])
            if v > 0.5:
                print(f"!! {e} hits {n}: {v:.1f} mm³")
                bad += 1
    print("fit check:", "OK" if not bad else f"{bad} problems")
    if "--no-render" not in sys.argv:
        render(pos, env)
        render(pos, env, [("", 18, -35)], "truck2-hero.png", (10, 10), 0.12, 110, figs_only=True)


COLOURS = {"red": (0.80, 0.10, 0.10), "black": (0.15, 0.15, 0.17), "yellow": (0.97, 0.76, 0.08)}


def mesh(shape, tol):
    verts, tris = shape.val().tessellate(tol, 0.3)
    v = [(p.x, p.y, p.z) for p in verts]
    return [[v[i] for i in tri] for tri in tris]


def render(pos, env, views=None, out_name="truck2-preview.png", size=(14, 12), tol=0.4, dpi=90, figs_only=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    light = (-0.4, -0.5, 0.75)
    ln = math.sqrt(sum(c * c for c in light))
    light = [c / ln for c in light]
    tris, cols = [], []

    def add(shape, rgb, alpha=1.0):
        for tri in mesh(shape, tol):
            (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = tri
            ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
            vx, vy, vz = x3 - x1, y3 - y1, z3 - z1
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            n = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
            k = 0.45 + 0.55 * abs(nx * light[0] + ny * light[1] + nz * light[2]) / n
            tris.append(tri)
            cols.append((*(min(1, c * k + 0.06) for c in rgb), alpha))

    for n, shp in pos.items():
        add(shp, COLOURS[t.PARTS[n][1]])
    if not figs_only:
        add(env["driver"], (0.3, 0.3, 0.35), 0.35)
        add(env["breakout"], (0.45, 0.25, 0.6), 0.5)
    add(env["fig1"], (0.95, 0.85, 0.2))
    add(env["fig2"], (0.95, 0.85, 0.2))

    views = views or [("3/4 view", 22, -35), ("front", 0, 0), ("right side", 0, -90), ("back", 0, 180)]
    fig = plt.figure(figsize=size, facecolor="white")
    rows = 2 if len(views) > 1 else 1
    for i, (title, elev, azim) in enumerate(views):
        ax = fig.add_subplot(rows, rows, i + 1, projection="3d", computed_zorder=False)
        ax.add_collection3d(Poly3DCollection(tris, facecolors=cols, edgecolors="none"))
        ax.set_xlim(-70, 70); ax.set_ylim(-70, 70); ax.set_zlim(-5, 135)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        if elev == 0:
            ax.set_proj_type("ortho")
        ax.set_axis_off()
        ax.set_title(title, fontsize=14)
    plt.tight_layout()
    out = HERE / out_name
    plt.savefig(out, dpi=dpi)
    print("wrote", out)


if __name__ == "__main__":
    main()
