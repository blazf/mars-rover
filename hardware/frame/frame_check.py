"""Fit check for frame.py, and frame.glb (the frame with both boards) for viewer.html.

    .venv-cad/bin/python hardware/frame/frame_check.py
"""
import numpy as np
import trimesh

import frame as f
from frame import box, BREAKOUT, DRIVER

RGB = {"black": (38, 38, 42), "driver": (40, 110, 60), "breakout": (60, 70, 160), "deck": (125, 128, 135),
       "buck": (190, 120, 40), "screw": (190, 192, 198), "yellow": (235, 190, 30)}


def boards():
    dz = f.PLATE_T + f.DRV_SO
    bz = f.SHELF_Z + f.PLATE_T + f.BRK_SO
    return {
        "driver": box(-DRIVER.w / 2, DRIVER.w / 2, -DRIVER.h / 2, DRIVER.h / 2, dz, dz + DRIVER.height),
        "breakout": box(-BREAKOUT.w / 2, BREAKOUT.w / 2, -BREAKOUT.h / 2, BREAKOUT.h / 2, bz, bz + BREAKOUT.height),
        "buck": box(-11, 11, f.BUCK_Y - 8.5, f.BUCK_Y + 8.5, f.ROOF_Z - 6, f.ROOF_Z),
    }


SCREW_L = 12.0


def screws():
    """The 4 long screws: guard + shelf + base."""
    seat = f.SHELF_TOP + f.POST_FLOOR
    return {f"screw{i}": f.cyl(x, y, seat - SCREW_L, seat, 3.0).union(f.cyl(x, y, seat, seat + 3, 5.5))
            for i, (x, y) in enumerate(f.PILLARS)}


def clearances():
    """Spaces that must stay free: hex key down each post, USB plug at both ends, terminal screws."""
    seat = f.SHELF_TOP + f.POST_FLOOR
    out = {f"key{i}": f.cyl(x, y, seat + 3, f.GUARD_TOP + 40, 5.5) for i, (x, y) in enumerate(f.PILLARS)}
    for s in (-1, 1):
        out[f"usb{s}"] = box(*sorted((s * 36.5, s * 90)), -8, 8, f.BOARD_TOP - 8, f.BOARD_TOP + 3)
        out[f"wires{s}"] = box(-33, 33, *sorted((s * 27.5, s * 36)), f.SHELF_TOP, f.BOARD_TOP - 2)
    for s in (-1, 1):                             # buck wires out of both ends of the pocket
        out[f"buckwires{s}"] = box(*sorted((s * 11, s * 34)), f.BUCK_Y - 6.5, f.BUCK_Y + 6.5, f.ROOF_Z - 6, f.ROOF_Z)
    y0, y1 = f.BUCK_Y - f.BUCK_W / 2, f.BUCK_Y + f.BUCK_W / 2
    out["fullbuck"] = box(-f.BUCK_L / 2, f.BUCK_L / 2, y0, y1, f.ROOF_Z - f.BUCK_H, f.ROOF_Z)
    for i, y in enumerate((y0 - 1.6, y1 + 0.1)):  # a 4 x 1.5 mm zip tie beside the biggest buck
        out[f"tie{i}"] = box(-2, 2, y, y + 1.5, f.ROOF_Z - f.BUCK_H, f.GUARD_TOP)
    return out


def clash(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


def main():
    built = f.build_all()
    env = boards()
    bad = 0
    for n, p in built.items():
        if len(p.solids().vals()) != 1:
            print(f"!! {n} is more than one piece")
            bad += 1
    names = list(built)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if clash(built[a], built[b]) > 0.5:
                print(f"!! {a} hits {b}")
                bad += 1
    for e, eb in env.items():
        for n in names:
            v = clash(eb, built[n])
            if v > 0.5:
                print(f"!! {e} hits {n}: {v:.1f} mm³")
                bad += 1
    for e, eb in {**screws(), **clearances()}.items():
        for n, p in [*built.items(), *((n, p) for n, p in env.items() if n != "buck")]:
            v = clash(eb, p)
            if v > 0.5:
                print(f"!! {e} hits {n}: {v:.1f} mm³")
                bad += 1
    nut_low = f.SHELF_Z - 1.8 - f.NUT_SLOT_T      # the nut can sit at the bottom of its slot
    tip = f.SHELF_TOP + f.POST_FLOOR - SCREW_L
    print(f"M3 x {SCREW_L:g}: tip {nut_low - tip:.1f} mm past the nut, {tip - (f.SHELF_Z - 10):.1f} mm above the hole's end")
    if tip > nut_low or tip < f.SHELF_Z - 10:
        print("!! screw length")
        bad += 1
    print("fit check:", "OK" if not bad else f"{bad} problems")

    scene = trimesh.Scene()
    # we printed the guard in yellow
    shapes = [(n, s, "yellow" if n == "guard" else f.PARTS[n][1]) for n, s in built.items()]
    shapes += [(n, s, n) for n, s in env.items()]
    shapes += [(n, s, "screw") for n, s in screws().items()]
    shapes.append(("deck", box(-120, 120, -60.5, 60.5, -3, 0), "deck"))
    for name, shape, colour in shapes:
        verts, tris = shape.val().tessellate(0.1, 0.2)
        v = np.array([(p.x, p.z, -p.y) for p in verts])       # glTF is y-up
        m = trimesh.Trimesh(v, np.array(tris), process=True)
        m.visual = trimesh.visual.ColorVisuals(m, face_colors=(*RGB[colour], 255))
        scene.add_geometry(m, node_name=name)
    scene.export(f.HERE / "frame.glb")
    print("wrote frame.glb")


if __name__ == "__main__":
    main()
