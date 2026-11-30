"""Blueprints and Bambu Studio print plates for the truck.

    .venv-cad/bin/python hardware/mount/truck_drawings.py

Writes:
  truck.svg        MR-004  general arrangement: side, front, top and 3D views, main sizes
  truck-parts.svg  MR-005  parts list with every printed part, screws, assembly order
  truck-red.3mf    print plate for the red parts      (open in Bambu Studio)
  truck-black.3mf  print plate for the black parts
"""

import math
import zipfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import cadquery as cq
from OCP.BRepLib import BRepLib
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape

import truck as t
from blueprint import THIN, Sheet

HERE = Path(__file__).parent
TODAY = date.today().isoformat()


# ---------------------------------------------------------------- projection
def project(shape, n, vx, deflection=0.08):
    """Visible edges of a shape seen from direction n (towards the viewer).
    Returns (sharp, smooth) lists of polylines in the view plane, x along vx."""
    hlr = HLRBRep_Algo()
    hlr.Add(shape.wrapped)
    hlr.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*n), gp_Dir(*vx))))
    hlr.Update()
    hlr.Hide()
    h = HLRBRep_HLRToShape(hlr)
    out = []
    for comps in ((h.VCompound(), h.OutLineVCompound()), (h.Rg1LineVCompound(),)):
        lines = []
        for c in comps:
            if c.IsNull():
                continue
            BRepLib.BuildCurves3d_s(c, 1e-6)
            for e in cq.Shape(c).Edges():
                curve = e._geomAdaptor()
                pts = GCPnts_QuasiUniformDeflection(curve, deflection, curve.FirstParameter(), curve.LastParameter())
                if pts.IsDone():
                    lines.append([(pts.Value(i + 1).X(), pts.Value(i + 1).Y()) for i in range(pts.NbPoints())])
        out.append(lines)
    return out


def draw_view(s, shape, n, vx, ox, oy, k):
    """Project and draw; model (u, v) in the view plane maps to sheet (ox + u*k, oy - v*k)."""
    sharp, smooth = project(shape, n, vx)
    tf = lambda lines: [[(ox + u * k, oy - v * k) for u, v in pts] for pts in lines]
    s.polylines(tf(sharp), 0.3)
    s.polylines(tf(smooth), THIN)


FRONT = ((1, 0, 0), (0, 1, 0))       # looking at the grill: truck's left on the right
RIGHT = ((0, -1, 0), (1, 0, 0))      # right side: front on the right
TOP = ((0, 0, 1), (1, 0, 0))         # from above: front on the right, left side up
ISO = ((1, -1, 0.8), (1, 1, 0))      # 3D view from front right


def assembled():
    built = {n: fn() for n, (fn, _, pos) in t.PARTS.items()}
    shapes = [built[n].translate(pos).val() for n, (_, _, pos) in t.PARTS.items() if pos is not None]
    # dish on its tilted pin (same as truck_check.py)
    mx, my, mz = t.PARTS["dish_mount"][2]
    d = (0, -math.sin(math.radians(30)), math.cos(math.radians(30)))
    base = (mx, my, mz + t.PLATE_H + 8)
    shapes.append(built["dish"].rotate((0, 0, 0), (1, 0, 0), 30)
                  .translate(tuple(base[i] + 6 * d[i] for i in range(3))).val())
    return built, cq.Compound.makeCompound(shapes)


def title(s, dwg, name, sub, scale, rev="A"):
    s.title_block([
        ("PROJECT", "MARS ROVER"),
        ("DRAWING NO.", dwg),
        ("PART", "ELECTRONICS BOX — TRUCK"),
        ("DESIGN", "FROM THE KID'S SKETCH"),
        ("SCALE", scale),
        ("UNITS", "mm"),
        ("DATE", TODAY),
        ("REV", rev),
    ], (name, sub))


# ---------------------------------------------------------------- MR-004
def general_arrangement(whole):
    s = Sheet()
    s.border()
    k = 0.5
    top_z = t.BODY_H + t.CAB_H
    ex_top = t.BODY_H + t.FLOOR + t.CAB_H - t.FLOOR + t.EX_TOP_ABOVE_ROOF

    # SIDE VIEW (right side)
    sx, sy = 100, 132
    draw_view(s, whole, *RIGHT, sx, sy, k)
    X = lambda x: sx + x * k
    Z = lambda z: sy - z * k
    s.dim_h(X(t.X0), X(t.CX0), sy + 8, fmt(t.CX0 - t.X0), from_y=sy)
    s.dim_h(X(t.CX0), X(t.X1), sy + 8, fmt(t.CAB_L), from_y=sy)
    s.dim_h(X(t.X0), X(t.X1), sy + 17, fmt(t.BODY_L), from_y=sy)
    s.dim_v(Z(t.BODY_H), Z(0), X(t.X0) - 8, fmt(t.BODY_H), from_x=X(t.X0))
    s.dim_v(Z(top_z), Z(0), X(t.X0) - 17, fmt(top_z), from_x=X(t.CX0))
    s.dim_v(Z(ex_top), Z(0), X(t.X0) - 26, fmt(ex_top), from_x=X(t.EX_X))
    s.view_label(sx, sy + 30, "RIGHT SIDE", "1:2")

    # FRONT VIEW
    fx, fy = 222, 132
    draw_view(s, whole, *FRONT, fx, fy, k)
    Y = lambda y: fx + y * k
    s.dim_h(Y(-t.BODY_W / 2), Y(t.BODY_W / 2), fy + 8, fmt(t.BODY_W), from_y=fy)
    s.dim_h(Y(-t.CAB_W / 2), Y(t.CAB_W / 2), Z(top_z) - 22, fmt(t.CAB_W), from_y=Z(top_z))
    s.leader(Y(t.EX_Y) - 1, Z(70), Y(t.EX_Y) - 18, Z(85), ["EXHAUST"], shelf=-1)
    s.leader(Y(20), Z(20), Y(60), Z(-8) + 0, ["GRILL: 11 SLOTS 4 WIDE", "WIRES + COOLING AIR"])
    s.view_label(fx, fy + 30, "FRONT", "1:2")

    # TOP VIEW, with the deck bolt pattern (hidden, under the floor)
    tx, ty = 100, 218
    draw_view(s, whole, *TOP, tx, ty, k)
    TX = lambda x: tx + x * k
    TY = lambda y: ty - y * k
    for x, y in t.DECK_BOLTS:
        s.circle(TX(x), TY(y), t.M3_CLEAR / 2 * k * 2, 0.25, dash="1 0.6")
    bx = sorted({round(x, 1) for x, _ in t.DECK_BOLTS})
    s.dim_h(TX(bx[0]), TX(bx[1]), TY(-t.BODY_W / 2) + 8, fmt(bx[1] - bx[0]), from_y=TY(-30))
    s.dim_h(TX(bx[1]), TX(bx[2]), TY(-t.BODY_W / 2) + 8, fmt(bx[2] - bx[1]), from_y=TY(-30))
    s.dim_v(TY(30), TY(-30), TX(t.X1) + 8, "60", from_x=TX(bx[2]))
    s.dim_v(TY(t.BODY_W / 2), TY(-t.BODY_W / 2), TX(t.X0) - 8, fmt(t.BODY_W), from_x=TX(t.X0))
    s.leader(TX(bx[0]) - 1.2, TY(30) - 1.2, TX(t.X0) - 4, TY(t.BODY_W / 2) - 12,
             ["6× Ø3.4 DECK BOLTS (USE 4)", "ON THE DECK'S 10 mm GRID"], shelf=1)
    s.view_label(tx, ty + 38, "TOP", "1:2")

    # 3D VIEW
    draw_view(s, whole, *ISO, 330, 120, 0.42)
    s.view_label(330, 162, "3D VIEW", "NTS")

    s.notes(170, 178, [
        "1. ALL DIMENSIONS IN MILLIMETRES.",
        "2. BODY, SEATS, HATCH, EXHAUST, DISH: RED.",
        "    CAB, ROOF, DISH MOUNT: BLACK.",
        "3. ROOF AND REAR DECK: LEGO STUDS FOR ADD-ONS.",
        "4. DRIVER IN THE BODY, PICO BOARD IN THE CAB.",
        "5. PARTS AND SCREWS: SEE MR-005.",
    ])
    title(s, "MR-004", "MARS ROVER TRUCK", "GENERAL ARRANGEMENT", "1:2")
    return s.svg()


# ---------------------------------------------------------------- MR-005
PART_INFO = [  # name, title, qty, notes
    ("body", "BODY", 1, "GRILL, DRIVER POSTS, DECK BOLTS"),
    ("cab", "CAB", 1, "PICO SHELF, WINDOWS, REAR DECK"),
    ("seats", "SEATS", 1, "LEGO STUDS FOR THE DRIVERS"),
    ("roof", "ROOF", 1, "LEGO STUDS, TRAP-DOOR HOLE"),
    ("hatch", "TRAP DOOR", 1, "DROPS INTO THE ROOF"),
    ("exhaust", "EXHAUST PIPE", 1, "PRINT LYING ON ITS FLAT"),
    ("dish_mount", "DISH MOUNT", 1, "2×2 LEGO BASE"),
    ("dish", "SATELLITE DISH", 1, "PRINT RIM DOWN"),
    ("stud_test", "STUD TEST", 1, "PRINT FIRST, TUNE STUD SIZE"),
]

SCREWS = [
    ("M3 × 10 SOCKET HEAD + NYLOC NUT + WASHER", 4, "BODY FLOOR → DECK"),
    ("M3 × 8 SOCKET HEAD", 4, "MDD20A → BODY POSTS"),
    ("M3 × 8 SOCKET HEAD", 4, "PICO BOARD → CAB POSTS"),
    ("M3 × 12 SOCKET HEAD", 4, "CAB → BODY CORNERS"),
]


def parts_sheet(built):
    s = Sheet()
    s.border()
    # thumbnails: each part from above, in print orientation, 1:2
    k = 0.5
    slots = [("body", 60, 50), ("cab", 135, 50), ("seats", 205, 45), ("roof", 255, 50),
             ("exhaust", 330, 40), ("hatch", 300, 72), ("dish_mount", 330, 72), ("dish", 365, 72),
             ("stud_test", 395, 45)]
    names = [p[0] for p in PART_INFO]
    for name, cx, cy in slots:
        part = built[name]
        if name in t.PRINT_FLIP:
            part = part.rotate((0, 0, 0), (1, 0, 0), t.PRINT_FLIP[name])
        if name == "exhaust":   # long part: show it standing across the slot
            part = part.rotate((0, 0, 0), (0, 0, 1), 90)
        bb = part.val().BoundingBox()
        part = part.translate((-bb.center.x, -bb.center.y, 0))
        draw_view(s, part.val(), *TOP, cx, cy, k)
        n = names.index(name) + 1
        bx, by = cx + bb.xlen * k / 2 + 3, cy - bb.ylen * k / 2 - 3
        s.circle(bx, by, 2.6, 0.3)
        s.text(bx, by + 1.1, str(n), size=3, bold=True)
    s.text(30, 92, "PRINTED PARTS, SEEN FROM ABOVE AS THEY SIT ON THE PRINT BED (1:2)", size=3, anchor="start")

    # parts table
    cols = [(20, "ITEM"), (32, "PART"), (72, "COLOUR"), (92, "QTY"), (104, "SIZE (mm)"), (140, "NOTES")]
    y0, row = 100, 6.2
    x_end = 225
    s.rect(18, y0, x_end - 18, row * (len(PART_INFO) + 1), 0.35)
    for x, head in cols:
        s.text(x, y0 + 4.3, head, size=2.8, anchor="start", bold=True)
    for i, (name, ttl, qty, note) in enumerate(PART_INFO):
        y = y0 + row * (i + 1)
        s.line(18, y, x_end, y, THIN)
        part = built[name]
        if name in t.PRINT_FLIP:
            part = part.rotate((0, 0, 0), (1, 0, 0), t.PRINT_FLIP[name])
        bb = part.val().BoundingBox()
        size = f"{bb.xlen:.0f} × {bb.ylen:.0f} × {bb.zlen:.0f}"
        colour = t.PARTS[name][1].upper() if name != "stud_test" else "ANY"
        for (x, _), val in zip(cols, (str(i + 1), ttl, colour, str(qty), size, note)):
            s.text(x, y + 4.3, val, size=2.8, anchor="start")
    for x, _ in cols[1:]:
        s.line(x - 2, y0, x - 2, y0 + row * (len(PART_INFO) + 1), THIN)

    # screws table
    y1 = y0 + row * (len(PART_INFO) + 1) + 10
    s.text(18, y1 - 2, "SCREWS (ALL M3, HEX KEY 2.5)", size=3.4, anchor="start", bold=True)
    s.rect(18, y1, x_end - 18, row * (len(SCREWS) + 1), 0.35)
    for x, head in ((20, "SCREW"), (110, "QTY"), (124, "WHERE")):
        s.text(x, y1 + 4.3, head, size=2.8, anchor="start", bold=True)
    for i, (scr, qty, where) in enumerate(SCREWS):
        y = y1 + row * (i + 1)
        s.line(18, y, x_end, y, THIN)
        for x, val in ((20, scr), (110, str(qty)), (124, where)):
            s.text(x, y + 4.3, val, size=2.8, anchor="start")
    for x in (108, 122):
        s.line(x, y1, x, y1 + row * (len(SCREWS) + 1), THIN)

    s.notes(240, 100, [
        "PRINT: 0.2 mm LAYERS, 3 WALLS, 15 % INFILL,",
        "PLA OR PETG, NO SUPPORTS.",
        "PLATES: truck-red.3mf, truck-black.3mf.",
        "",
        "ASSEMBLY",
        "1. BOLT BODY TO DECK, GRILL FORWARD.",
        "2. MDD20A ON ITS POSTS, BIG TERMINAL TO THE BACK.",
        "3. PICO BOARD ON THE CAB, USB TO THE BACK.",
        "4. CONTROL WIRES DOWN THE SLOTS, SCREW CAB ON.",
        "5. SEATS, MINIFIGS, ROOF, TRAP DOOR.",
        "6. EXHAUST THROUGH THE ROOF RING INTO ITS SOCKET.",
        "7. DISH MOUNT ON ANY STUDS, DISH ON ITS PIN.",
        "",
        "OPENING UP",
        "PICO BOARD: LIFT ROOF, LIFT SEATS.",
        "DRIVER: 4 CAB SCREWS OUT, LIFT CAB OFF.",
    ], heading="HOW TO")
    title(s, "MR-005", "MARS ROVER TRUCK", "PARTS, SCREWS AND ASSEMBLY", "1:2")
    return s.svg()


def fmt(v):
    return f"{v:.0f}" if abs(v - round(v)) < 0.05 else f"{v:.1f}"


# ---------------------------------------------------------------- 3MF plates
def plate_3mf(path, items, bed=256.0):
    """items: list of (name, shape) already in print orientation. Laid out in a
    simple row-packing on the bed, each part its own object for Bambu Studio."""
    objects, builds = [], []
    x, y, row_h, gap = 8.0, 8.0, 0.0, 8.0
    for i, (name, shape) in enumerate(items, start=1):
        bb = shape.BoundingBox()
        if x + bb.xlen > bed - 8:
            x, y, row_h = 8.0, y + row_h + gap, 0.0
        dx, dy, dz = x - bb.xmin, y - bb.ymin, -bb.zmin
        verts, tris = shape.tessellate(0.05, 0.1)
        # tessellate() gives every face its own vertices; weld the shared ones so
        # the mesh is one closed skin (else the slicer's repair can fill holes)
        index, welded, remap = {}, [], []
        for p in verts:
            key = (round(p.x + dx, 4), round(p.y + dy, 4), round(p.z + dz, 4))
            if key not in index:
                index[key] = len(welded)
                welded.append(key)
            remap.append(index[key])
        tris = [(remap[a], remap[b], remap[c]) for a, b, c in tris]
        tris = [tri for tri in tris if len(set(tri)) == 3]
        v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in welded)
        tr = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
        objects.append(f'<object id="{i}" name="{escape(name)}" type="model"><mesh>'
                       f'<vertices>{v}</vertices><triangles>{tr}</triangles></mesh></object>')
        builds.append(f'<item objectid="{i}"/>')
        x += bb.xlen + gap
        row_h = max(row_h, bb.ylen)
    if y + row_h > bed:
        raise ValueError(f"{path.name}: parts do not fit on the bed")
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objects)}</resources><build>{"".join(builds)}</build></model>')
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


def plates(built):
    out = {}
    for colour in ("red", "black"):
        items = []
        names = [n for n, (_, c, _) in t.PARTS.items() if c == colour]
        for name in sorted(names, key=lambda n: -built[n].val().BoundingBox().xlen):
            part = built[name]
            if name in t.PRINT_FLIP:
                part = part.rotate((0, 0, 0), (1, 0, 0), t.PRINT_FLIP[name])
            items.append((name, part.val()))
        path = HERE / f"truck-{colour}.3mf"
        plate_3mf(path, items)
        out[colour] = [n for n, _ in items]
    return out


def main():
    built, whole = assembled()
    (HERE / "truck.svg").write_text(general_arrangement(whole))
    print("wrote truck.svg (MR-004)")
    (HERE / "truck-parts.svg").write_text(parts_sheet(built))
    print("wrote truck-parts.svg (MR-005)")
    for colour, names in plates(built).items():
        print(f"wrote truck-{colour}.3mf: {', '.join(names)}")
    for name in ("body", "cab", "seats", "roof", "hatch", "exhaust", "dish_mount", "dish"):
        print(f"  {name:10s} {built[name].val().Volume() / 1000:6.1f} cm³")


if __name__ == "__main__":
    main()
