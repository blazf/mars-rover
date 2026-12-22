"""The frame on the whole rover, for viewer.html (?m=rover.glb).

    .venv-cad/bin/python hardware/frame/rover_render.py

The rover is drawn from the measurements on MR-006: a 385 x 121 mm deck, a lower chassis
box, six Ø125 x 64 mm wheels on axles 165 mm apart, wheel tops 12 mm under the deck top.
Shapes are simple stand-ins, not the real parts. The frame sits at the front of the deck.
"""
import numpy as np
import trimesh

import frame as f
from frame import box, cyl
from frame_check import boards

DECK_L, DECK_W, DECK_T = 385.0, 121.0, 2.0
WHEEL_D, WHEEL_IN, WHEEL_OUT = 125.0, 85.5, 150.0
AXLE_Z = -12.0 - WHEEL_D / 2
AXLES = (-165.0, 0.0, 165.0)                     # from the deck centre
FRAME_X = DECK_L / 2 - (f.BASE_L / 2 + 11)       # frame's lugs at the deck's front edge

COL = {"frame": (38, 38, 42), "driver": (40, 110, 60), "breakout": (60, 70, 160),
       "deck": (52, 54, 60), "chassis": (70, 72, 78), "tyre": (28, 28, 30), "hub": (200, 202, 208),
       "axle": (150, 150, 155), "buck": (190, 120, 40), "yellow": (235, 190, 30)}


def ycyl(x, z, y0, y1, d):
    import cadquery as cq
    a, b = sorted((y0, y1))
    return cq.Workplane("XZ").center(x, z).circle(d / 2).extrude((b - a) / 2, both=True).translate((0, (a + b) / 2, 0))


def rover():
    hl, hw = DECK_L / 2, DECK_W / 2
    parts = [("deck", box(-hl, hl, -hw, hw, -DECK_T, 0), "deck")]
    for s in (-1, 1):                            # the deck's bent-down side flanges
        parts.append((f"flange{s}", box(-hl, hl, *sorted((s * hw, s * (hw - DECK_T))), -25, 0), "deck"))
    parts.append(("chassis", box(-170, 170, -hw + 2, hw - 2, -78, -35).edges("|X").fillet(4), "chassis"))
    for i, ax in enumerate(AXLES):
        for s in (-1, 1):
            yi, yo = s * WHEEL_IN, s * WHEEL_OUT
            tyre = ycyl(ax, AXLE_Z, yi, yo, WHEEL_D).edges().fillet(10)
            parts.append((f"tyre{i}{s}", tyre, "tyre"))
            parts.append((f"hub{i}{s}", ycyl(ax, AXLE_Z, yo - s * 0.5, yo + s * 1.0, 70), "hub"))
            parts.append((f"axle{i}{s}", ycyl(ax, AXLE_Z, s * (hw - 2), yi, 12), "axle"))
    return parts


def main():
    scene = trimesh.Scene()
    built = f.build_all()
    items = rover()
    items += [(n, s.translate((FRAME_X, 0, 0)), "yellow" if n == "guard" else "frame")   # guard printed in yellow
              for n, s in built.items()]
    items += [(n, s.translate((FRAME_X, 0, 0)), n) for n, s in boards().items()]
    for name, shape, colour in items:
        verts, tris = shape.val().tessellate(0.2, 0.2)
        v = np.array([(p.x, p.z, -p.y) for p in verts])       # glTF is y-up
        m = trimesh.Trimesh(v, np.array(tris), process=True)
        m.visual = trimesh.visual.ColorVisuals(m, face_colors=(*COL[colour], 255))
        scene.add_geometry(m, node_name=name)
    scene.export(f.HERE / "rover.glb")
    print("wrote rover.glb, frame centre at x =", FRAME_X)


if __name__ == "__main__":
    main()
