"""Fit check for frame.py, and frame.glb (the frame with both boards) for viewer.html.

    .venv-cad/bin/python hardware/frame/frame_check.py
"""
import numpy as np
import trimesh

import frame as f
from frame import box, BREAKOUT, DRIVER

RGB = {"black": (38, 38, 42), "driver": (40, 110, 60), "breakout": (60, 70, 160), "deck": (125, 128, 135)}


def boards():
    dz = f.PLATE_T + f.DRV_SO
    bz = f.SHELF_Z + f.PLATE_T + f.BRK_SO
    return {
        "driver": box(-DRIVER.w / 2, DRIVER.w / 2, -DRIVER.h / 2, DRIVER.h / 2, dz, dz + DRIVER.height),
        "breakout": box(-BREAKOUT.w / 2, BREAKOUT.w / 2, -BREAKOUT.h / 2, BREAKOUT.h / 2, bz, bz + BREAKOUT.height),
    }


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
    print("fit check:", "OK" if not bad else f"{bad} problems")

    scene = trimesh.Scene()
    shapes = [(n, s, f.PARTS[n][1]) for n, s in built.items()] + [(n, s, n) for n, s in env.items()]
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
