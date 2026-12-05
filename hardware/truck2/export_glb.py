"""Assembled truck2 as a coloured GLB (for viewer.html).

    .venv-cad/bin/python hardware/truck2/export_glb.py
"""
import numpy as np
import trimesh

import truck2 as t

RGB = {"red": (200, 25, 25), "black": (38, 38, 42), "yellow": (245, 190, 20), "rover": (125, 128, 135)}


def main():
    scene = trimesh.Scene()
    for name, part in t.build_all().items():
        if name in t.LOOSE:
            continue
        verts, tris = part.val().tessellate(0.1, 0.2)
        v = np.array([(p.x, p.z, -p.y) for p in verts])          # glTF is y-up
        m = trimesh.Trimesh(v, np.array(tris), process=True)
        m.visual = trimesh.visual.ColorVisuals(m, face_colors=(*RGB[t.PARTS[name][1]], 255))
        scene.add_geometry(m, node_name=name)
    import check2
    for name, shape in check2.rover().items():           # the rover itself, wheels at rest
        if name.endswith("up"):
            continue
        verts, tris = shape.val().tessellate(0.3, 0.3)
        v = np.array([(p.x, p.z, -p.y) for p in verts])
        m = trimesh.Trimesh(v, np.array(tris), process=True)
        m.visual = trimesh.visual.ColorVisuals(m, face_colors=(*RGB["rover"], 255))
        scene.add_geometry(m, node_name="rover_" + name)
    out = t.HERE / "truck2.glb"
    scene.export(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
