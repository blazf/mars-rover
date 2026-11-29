"""Fit checks and preview image for truck.py.

    .venv-cad/bin/python hardware/mount/truck_check.py    # prints clashes, writes truck-preview.png
"""

import math
from pathlib import Path

import cadquery as cq

import truck as t
from boards import BREAKOUT, DRIVER

HERE = Path(__file__).parent


def placed(name, built):
    _, _, pos = t.PARTS[name]
    return built[name].translate(pos)


def envelopes():
    """Boxes for the things that go inside: boards (with clearance) and minifigs."""
    drv_z0 = t.FLOOR + t.DRV_SO                # board bottom, on the standoffs
    drv = t.box(t.DRV_CX - DRIVER.w / 2, t.DRV_CX + DRIVER.w / 2, -DRIVER.h / 2, DRIVER.h / 2,
                drv_z0, drv_z0 + DRIVER.height)
    bz0 = t.BODY_H + t.FLOOR + t.BRK_SO
    brk = t.box(t.CAB_CX - BREAKOUT.w / 2, t.CAB_CX + BREAKOUT.w / 2, -BREAKOUT.h / 2, BREAKOUT.h / 2,
                bz0, bz0 + BREAKOUT.height)
    fz = t.BODY_H + t.LEDGE_Z + t.SEAT_T + t.STUD_H   # standing on the studs
    figs = [t.box(t.CAB_CX + x - 8, t.CAB_CX + x + 8, -10 + y, 10 + y, fz, fz + 40) for x, y in ((-12, 14), (-12, -14))]
    return {"driver": drv, "breakout": brk, "fig1": figs[0], "fig2": figs[1]}


def clash(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


def main():
    built = {n: fn() for n, (fn, _, _) in t.PARTS.items()}
    for n, part in built.items():
        solids = len(part.solids().vals())
        if solids != 1:
            print(f"!! {n} is {solids} separate pieces")
    pos = {n: placed(n, built) for n, (_, _, p) in t.PARTS.items() if p is not None}
    # the dish sits on the mount's tilted pin (pin tilted 30 deg towards -y)
    mx, my, mz = t.PARTS["dish_mount"][2]
    d = (0, -math.sin(math.radians(30)), math.cos(math.radians(30)))
    base = (mx, my, mz + t.PLATE_H + 8)
    pos["dish"] = (built["dish"].rotate((0, 0, 0), (1, 0, 0), 30)
                   .translate(tuple(base[i] + 6 * d[i] for i in range(3))))
    env = envelopes()
    names = list(pos)
    bad = 0
    for i, a in enumerate(names):          # parts against parts
        for b in names[i + 1:]:
            v = clash(pos[a], pos[b])
            if v > 0.5:
                print(f"!! {a} hits {b}: {v:.1f} mm³")
                bad += 1
    for e, box in env.items():             # parts against boards / figures
        for n in names:
            v = clash(box, pos[n])
            if v > 0.5:
                print(f"!! {e} hits {n}: {v:.1f} mm³")
                bad += 1
    print("fit check:", "OK" if not bad else f"{bad} clashes")
    render(pos, env)
    render(pos, env, [("", 16, -38)], "truck-hero.png", (10, 10), 0.12, 110)


# ---------------------------------------------------------------- preview
COLOURS = {"red": (0.80, 0.12, 0.12), "black": (0.16, 0.16, 0.18)}


def mesh(shape, tol=0.4):
    verts, tris = shape.val().tessellate(tol, 0.3)
    v = [(p.x, p.y, p.z) for p in verts]
    return [[v[i] for i in tri] for tri in tris]


def render(pos, env, views=None, out_name="truck-preview.png", size=(14, 12), tol=0.4, dpi=90):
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
    add(env["driver"], (0.3, 0.3, 0.35), 0.35)
    add(env["breakout"], (0.45, 0.25, 0.6), 0.5)
    add(env["fig1"], (0.95, 0.8, 0.1))
    add(env["fig2"], (0.95, 0.8, 0.1))

    views = views or [("3/4 view", 22, -50), ("front", 0, 0), ("right side", 0, -90), ("left side", 0, 90)]
    fig = plt.figure(figsize=size, facecolor="white")
    rows = 2 if len(views) > 1 else 1
    for i, (title, elev, azim) in enumerate(views):
        ax = fig.add_subplot(rows, rows, i + 1, projection="3d", computed_zorder=False)
        ax.add_collection3d(Poly3DCollection(tris, facecolors=cols, edgecolors="none"))
        ax.set_xlim(-70, 70); ax.set_ylim(-70, 70); ax.set_zlim(0, 140)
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
