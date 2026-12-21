"""Electronics frame: a plain, open frame that holds the MDD20A motor driver and the
Pico screw-terminal board on the rover's deck. Black only; the outside shell
(hardware/truck2) comes later and screws onto the shell lugs.

    .venv-cad/bin/python hardware/frame/frame.py     # writes stl/*.stl

  BASE   flat plate, bolts to the deck grid with 4 x M3. Driver standoffs, 4 pillars,
         4 lugs for the future shell. Prints flat, pillars up.
  SHELF  flat plate on the pillars, the Pico board on top. Prints flat.
  GUARD  roof over the Pico board for when the rover falls or rolls over, with a pocket
         for the buck converter under it. Its 4 hollow posts stand on the shelf over the
         pillars; one M3 x 12 down each post holds guard, shelf and base together.
         Prints upside down, no supports.

Every screw goes into a trapped M3 nut (no threads cut in plastic), so the frame can
be taken apart and put together as often as needed. Screws: the DFDU M3 kit.
Coordinates: x along the rover (front +), y across, z up from the deck top, mm.
"""

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "mount"))
from boards import BREAKOUT, DRIVER          # noqa: E402
from deck import PITCH                       # noqa: E402

# ---------------- hardware -------------------------------------------------
M3_CLEAR, BOSS_D = 3.4, 7.0
NUT_AF, NUT_T = 5.5, 2.4                     # M3 nut: across flats, thickness
NUT_SLOT_W, NUT_SLOT_T = NUT_AF + 0.25, NUT_T + 0.25

# ---------------- sizes ----------------------------------------------------
PLATE_T = 3.0                                # base and shelf thickness
BASE_L, BASE_W, CORNER_R = 100.0, 112.0, 6.0  # x along the rover, y across
DRV_SO = 6.0                                 # driver standoffs: clear the pins under the board
BRK_SO = 5.0                                 # Pico board standoffs
SHELF_Z = PLATE_T + DRV_SO + DRIVER.height + 4   # 40: shelf bottom, 4 mm above the driver
PILLAR_D = 9.0
PILLARS = [(sx * 44.0, sy * 50.0) for sx in (-1, 1) for sy in (-1, 1)]       # outside the driver
DECK_BOLTS = [(sx * 3 * PITCH, sy * 5 * PITCH) for sx in (-1, 1) for sy in (-1, 1)]   # on the 10 mm grid
SHELL_LUGS = [(sx * (BASE_L / 2 + 5), sy * 30.0) for sx in (-1, 1) for sy in (-1, 1)]
LUG_D = 12.0

SHELF_TOP = SHELF_Z + PLATE_T                # 43
BOARD_TOP = SHELF_TOP + BRK_SO + BREAKOUT.height   # 65: top of the Pico
GUARD_GAP = 10.0                             # air between the Pico and the roof (wires, roof bending in a fall)
ROOF_Z = BOARD_TOP + GUARD_GAP               # 75: underside of the roof
GUARD_TOP = ROOF_Z + PLATE_T                 # 78
POST_D, POST_BORE = 11.0, 6.6                # hollow posts: the screw head and hex key go down inside
POST_FLOOR = 4.0                             # plastic under the screw head
GUARD_WALL = 3.0
SIDE_LIP, END_LIP = 12.0, 6.0                # wall under the roof edge; shallow at the ends for the USB plug
BUCK_L, BUCK_W, BUCK_H = 26.0, 18.0, 8.0     # pocket: MP1584EN board (up to 22 x 17) wrapped in heat-shrink
BUCK_Y = 42.0                                # pocket centre, beside the Pico board
TIE_W = 4.4                                  # zip tie slots (ties up to 4 mm wide)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(x, y, z0, z1, d):
    return cq.Workplane().circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def plate(z0):
    return box(-BASE_L / 2, BASE_L / 2, -BASE_W / 2, BASE_W / 2, z0, z0 + PLATE_T).edges("|Z").fillet(CORNER_R)


def window(x0, x1, y0, y1, z0, r=4.0):
    return box(x0, x1, y0, y1, z0 - 1, z0 + PLATE_T + 1).edges("|Z").fillet(r)


def nut_pocket(x, y, z0):
    """Hex pocket for an M3 nut, open at the bottom face z0."""
    d = NUT_AF / math.cos(math.pi / 6) + 0.3
    return cq.Workplane().polygon(6, d).extrude(NUT_T + 0.2).translate((x, y, z0 - 0.01))


def nut_slot(x, y, z_top, dx):
    """Slot a nut slides into from the side of a pillar; open towards dx (+1/-1 along x)."""
    w = NUT_SLOT_W
    return box(*sorted((x - dx * w / 2, x + dx * 8)), y - w / 2, y + w / 2, z_top - NUT_SLOT_T, z_top)


def driver_holes():
    return [(-DRIVER.w / 2 + hx, -DRIVER.h / 2 + hy) for hx, hy in DRIVER.holes()]


def board_holes():
    return [(-BREAKOUT.w / 2 + hx, -BREAKOUT.h / 2 + hy) for hx, hy in BREAKOUT.holes()]


# =========================================================================
def base():
    b = plate(0)
    for x, y in SHELL_LUGS:                       # lugs for the future shell
        edge = math.copysign(BASE_L / 2 - 2, x)
        b = b.union(cyl(x, y, 0, PLATE_T, LUG_D)).union(box(*sorted((x, edge)), y - LUG_D / 2, y + LUG_D / 2, 0, PLATE_T))
    b = b.cut(window(-32, 32, -28, 28, 0))        # wires down to the deck, less plastic
    for x, y in driver_holes():                   # driver standoffs, nut underneath
        b = b.union(cyl(x, y, 0, PLATE_T + DRV_SO, BOSS_D))
    for x, y in PILLARS:                          # pillars for the shelf, nut slot near the top
        b = b.union(cyl(x, y, 0, SHELF_Z, PILLAR_D))
    for x, y in driver_holes():
        b = b.cut(cyl(x, y, -1, PLATE_T + DRV_SO + 1, M3_CLEAR)).cut(nut_pocket(x, y, 0))
    for x, y in PILLARS:
        b = b.cut(cyl(x, y, SHELF_Z - 10, SHELF_Z + 1, M3_CLEAR))
        b = b.cut(nut_slot(x, y, SHELF_Z - 1.8, 1 if x > 0 else -1))
    for x, y in DECK_BOLTS:
        b = b.cut(cyl(x, y, -1, PLATE_T + 1, M3_CLEAR))
    for x, y in SHELL_LUGS:
        b = b.cut(cyl(x, y, -1, PLATE_T + 1, M3_CLEAR)).cut(nut_pocket(x, y, 0))
    return b


def shelf():
    s = plate(SHELF_Z)
    top = SHELF_Z + PLATE_T
    for x, y in board_holes():                    # Pico board standoffs, nut underneath
        s = s.union(cyl(x, y, SHELF_Z, top + BRK_SO, BOSS_D))
    for x, y in board_holes():
        s = s.cut(cyl(x, y, SHELF_Z - 1, top + BRK_SO + 1, M3_CLEAR)).cut(nut_pocket(x, y, SHELF_Z))
    for x, y in PILLARS:
        s = s.cut(cyl(x, y, SHELF_Z - 1, top + 1, M3_CLEAR))
    for sy in (-1, 1):                            # wire slots beside both terminal rows
        y = sy * (BREAKOUT.h / 2 + 3.5)
        s = s.cut(window(-33, 33, y - 2.5, y + 2.5, SHELF_Z, r=2.4))
    s = s.cut(window(-14, 14, -8, 8, SHELF_Z))   # control wires straight down to the driver
    for sx in (-1, 1):                            # a little lighter at the ends
        s = s.cut(window(sx * 40 - 4, sx * 40 + 4, -30, 30, SHELF_Z, r=3))
    return s


def prism(pts, plane, a, b):
    """Polygon extruded from a to b along the plane's third axis ("XZ" -> y, "YZ" -> x)."""
    w = cq.Workplane(plane).polyline(pts).close().extrude(b - a)
    return w.translate((0, b, 0)) if plane == "XZ" else w.translate((a, 0, 0))   # XZ extrudes towards -y


def guard():
    outline = box(-BASE_L / 2, BASE_L / 2, -BASE_W / 2, BASE_W / 2, SHELF_TOP, GUARD_TOP).edges("|Z").fillet(CORNER_R)
    t = GUARD_WALL
    inside = box(-BASE_L / 2 + t, BASE_L / 2 - t, -BASE_W / 2 + t, BASE_W / 2 - t, SHELF_TOP - 1, ROOF_Z)
    g = outline.cut(inside.edges("|Z").fillet(CORNER_R - t))
    # Big openings on all 4 sides, narrower at the top: what's left are the corner walls and a lip
    lo, hi = SHELF_TOP - 1, ROOF_Z - SIDE_LIP
    g = g.cut(prism([(-36, lo), (36, lo), (26, hi), (-26, hi)], "XZ", -BASE_W, BASE_W))
    hi = ROOF_Z - END_LIP
    g = g.cut(prism([(-40, lo), (40, lo), (32, hi), (-32, hi)], "YZ", -BASE_L, BASE_L))
    for y in (-22, -11, 0, 11, 22):               # air, and to see the LED
        g = g.cut(box(-34, 34, y - 3, y + 3, ROOF_Z - 1, GUARD_TOP + 1).edges("|Z").fillet(2.9))
    for x in (-18, 18):                           # ribs under the roof, clear of the buck wires
        g = g.union(box(x - 1.5, x + 1.5, -BASE_W / 2 + 1, 30, ROOF_Z - 5, GUARD_TOP))

    # Buck pocket, open in the middle of each end for the wires, 2 zip tie slots
    y0, y1 = BUCK_Y - BUCK_W / 2, BUCK_Y + BUCK_W / 2
    zb = ROOF_Z - BUCK_H
    g = g.cut(box(-BUCK_L / 2, BUCK_L / 2, y0, y1, zb - 1, ROOF_Z))
    ring = box(-BUCK_L / 2 - 2, BUCK_L / 2 + 2, y0 - 2, y1 + 2, zb, ROOF_Z + 0.5)
    ring = ring.cut(box(-BUCK_L / 2, BUCK_L / 2, y0, y1, zb - 1, ROOF_Z + 1))
    ring = ring.cut(box(-BUCK_L, BUCK_L, y0 + 2, y1 - 2, zb - 1, ROOF_Z + 1))
    # The tie comes up through gaps in the two long walls, so a buck of any width leaves it room
    ring = ring.cut(box(-TIE_W / 2 - 0.4, TIE_W / 2 + 0.4, y0 - 3, y1 + 3, zb - 1, ROOF_Z))
    g = g.union(ring)
    for a, b in ((y0 - 2, y0), (y1, y1 + 2)):
        g = g.cut(box(-TIE_W / 2, TIE_W / 2, a, b, ROOF_Z - 1, GUARD_TOP + 1))
    g = g.cut(box(-TIE_W / 2, TIE_W / 2, y0 - 2, y1 + 2, GUARD_TOP - 1.4, GUARD_TOP + 1))   # tie lies below the surface

    for x, y in PILLARS:
        g = g.union(cyl(x, y, SHELF_TOP, GUARD_TOP, POST_D))
    seat = SHELF_TOP + POST_FLOOR
    for x, y in PILLARS:
        bore = cyl(x, y, seat, GUARD_TOP + 1, POST_BORE)
        g = g.cut(bore).cut(cyl(x, y, SHELF_TOP - 1, seat, M3_CLEAR))
        # Printed upside down the seat hangs over the bore: two 0.4 mm steps let it bridge
        c, r = M3_CLEAR / 2, POST_BORE / 2
        g = g.cut(cyl(x, y, seat - 0.4, seat + 0.1, POST_BORE).intersect(box(x - r, x + r, y - c, y + c, seat - 1, seat + 1)))
        g = g.cut(box(x - c, x + c, y - c, y + c, seat - 0.8, seat))
    return g


PARTS = {"base": (base, "black"), "shelf": (shelf, "black"), "guard": (guard, "black")}


def build_all():
    return {n: fn() for n, (fn, _) in PARTS.items()}


def print_pose(name, shape):
    if name == "guard":                           # roof on the bed
        shape = shape.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = shape.val().BoundingBox()
    return shape.translate((-bb.center.x, -bb.center.y, -bb.zmin))


def main():
    out = HERE / "stl"
    out.mkdir(exist_ok=True)
    built = build_all()
    for name, part in built.items():
        p = print_pose(name, part)
        cq.exporters.export(p, str(out / f"{name}.stl"), tolerance=0.05, angularTolerance=0.1)
        bb = p.val().BoundingBox()
        print(f"{name:6s} {bb.xlen:6.1f} x {bb.ylen:5.1f} x {bb.zlen:5.1f} mm  {p.val().Volume() / 1000:5.1f} cm³")
    print(f"frame: shelf top at {SHELF_Z + PLATE_T:g} mm, board top at {SHELF_Z + PLATE_T + BRK_SO + BREAKOUT.height:g} mm")
    print(f"guard: top at {GUARD_TOP:g} mm")
    return built


if __name__ == "__main__":
    main()
