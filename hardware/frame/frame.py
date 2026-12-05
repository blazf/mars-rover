"""Electronics frame: a plain, open frame that holds the MDD20A motor driver and the
Pico screw-terminal board on the rover's deck. Black only; the outside shell
(hardware/truck2) comes later and screws onto the shell lugs.

    .venv-cad/bin/python hardware/frame/frame.py     # writes stl/*.stl

  BASE   flat plate, bolts to the deck grid with 4 x M3. Driver standoffs, 4 pillars,
         4 lugs for the future shell. Prints flat, pillars up.
  SHELF  flat plate on the pillars, the Pico board on top. Prints flat.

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


PARTS = {"base": (base, "black"), "shelf": (shelf, "black")}


def build_all():
    return {n: fn() for n, (fn, _) in PARTS.items()}


def print_pose(name, shape):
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
    return built


if __name__ == "__main__":
    main()
