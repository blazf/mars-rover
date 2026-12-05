"""Bambu Studio print plates for truck2 (multi-colour, AMS): one 3MF per plate,
parts already laid out on the 256 x 256 bed in print orientation.

The body, the cab and the fenders are multi-part objects: the black shell plus the
red and yellow trim printed in place. With Bambu Studio installed each plate is made
a P2S project with every part's filament set: AMS slot 1 black, 2 red, 3 yellow.

    .venv-cad/bin/python hardware/truck2/plates2.py
"""
import zipfile
from html import escape

import bambu
import truck2 as t

PLATES = {
    "truck2-plate-1-body.3mf": ["body", "shelf"],
    "truck2-plate-2-cab.3mf": ["cab", "roof"],
    "truck2-plate-3-parts.3mf": ["seats", "pole", "dish", "handle_l", "handle_r", "roof_rail",
                                 "tow_handle", "collar", "dish_mount", "stud_test"],
    "truck2-plate-4-fenders.3mf": ["fender_l", "fender_r"],
}
BED, MARGIN, GAP = 256.0, 8.0, 8.0


def mesh_xml(shape, dx, dy, dz):
    verts, tris = shape.tessellate(0.05, 0.1)
    index, welded, remap = {}, [], []
    for p in verts:                      # weld: one closed skin per part
        key = (round(p.x + dx, 4), round(p.y + dy, 4), round(p.z + dz, 4))
        if key not in index:
            index[key] = len(welded)
            welded.append(key)
        remap.append(index[key])
    tris = [(remap[a], remap[b], remap[c]) for a, b, c in tris]
    tris = [tr for tr in tris if len(set(tr)) == 3]
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in welded)
    tr = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
    return f"<mesh><vertices>{v}</vertices><triangles>{tr}</triangles></mesh>"


def write_plate(path, objects):
    """objects: list of (name, [(part_name, colour, cq.Shape), ...]) in print pose."""
    res, build, oid = [], [], 0
    x, y, row_h = MARGIN, MARGIN, 0.0
    for name, parts in objects:
        bbs = [s.BoundingBox() for _, _, s in parts]
        x0, x1 = min(b.xmin for b in bbs), max(b.xmax for b in bbs)
        y0, y1 = min(b.ymin for b in bbs), max(b.ymax for b in bbs)
        z0 = min(b.zmin for b in bbs)
        if x + (x1 - x0) > BED - MARGIN:
            x, y, row_h = MARGIN, y + row_h + GAP, 0.0
        dx, dy, dz = x - x0, y - y0, -z0
        comp = []
        for pname, colour, s in parts:
            oid += 1
            label = pname if len(parts) == 1 else f"{pname} ({colour})"
            res.append(f'<object id="{oid}" name="{escape(label)}" type="model">{mesh_xml(s, dx, dy, dz)}</object>')
            comp.append(oid)
        if len(comp) > 1:                # multi-part object
            oid += 1
            cs = "".join(f'<component objectid="{c}"/>' for c in comp)
            res.append(f'<object id="{oid}" name="{escape(name)}" type="model"><components>{cs}</components></object>')
        build.append(f'<item objectid="{oid}"/>')
        x += (x1 - x0) + GAP
        row_h = max(row_h, y1 - y0)
    if y + row_h > BED - MARGIN:
        raise ValueError(f"{path.name}: parts do not fit on the bed")
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(res)}</resources><build>{"".join(build)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
                   '</Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
                   'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)


def main():
    built = t.build_all()
    used = set()
    for fname, names in PLATES.items():
        objects = []
        for n in names:
            members = t.GROUPS.get(n, [n])
            used.update(members)
            parts = [(m, t.PARTS[m][1], t.print_pose(m, built[m], built[n]).val()) for m in members]
            objects.append((n, parts))
        path = t.HERE / fname
        write_plate(path, objects)
        if bambu.available():          # make it a P2S project with each part's filament set
            bambu.convert(path, path, [(n, [(m, c) for m, c, _ in parts]) for n, parts in objects])
        print("wrote", fname, "-", ", ".join(names), "(Bambu project)" if bambu.available() else "")
    missing = set(t.PARTS) - used
    assert not missing, missing


if __name__ == "__main__":
    main()
