"""Electronics box shaped like a truck (design by the kid, see docs/build-log.md).

    .venv-cad/bin/python hardware/mount/truck.py      # writes stl/*.stl + truck-preview.png

Stack, bottom to top:
  BODY  (red)    floor + walls + front grill. Bolts to the deck grid with M3.
                 The MDD20A sits inside on 4 standoffs, front bay holds spare wire.
  CAB   (black)  its floor is the shelf for the Pico screw-terminal board; the
                 wide flange screws onto the body. Windows, a ledge for the seats.
  SEATS (red)    LEGO-stud plate the minifig drivers sit on. Lifts out.
  ROOF  (black)  LEGO-stud plate with a trap-door hole. Add-ons click onto studs.
  HATCH (red)    the trap door: 2x2 studs, drops into the roof.
  EXHAUST (red)  pipe hugging the cab: socket on the cab flange -> roof ear.
  DISH  (red) + DISH_MOUNT (black)   add-on: 2x2 LEGO base, tilted satellite dish.

Every part prints flat side down without supports. Coordinates: x forward,
y to the left, z up; mm. Board sizes come from boards.py, the deck grid from deck.py.
"""

import math
from pathlib import Path

import cadquery as cq

from boards import BREAKOUT, DRIVER
from deck import PITCH as DECK_PITCH

# ---------------- print and hardware --------------------------------------
WALL = 2.4
FLOOR = 3.0
CLEAR = 0.3           # gap between parts that slot together
M3_TAP = 2.8          # self-tapping M3 into plastic
M3_CLEAR = 3.4        # M3 passes through
BOSS_D = 7.0

# ---------------- LEGO (test with stud_test.stl first, then tune) ---------
STUD_P = 8.0          # stud pitch
STUD_D = 4.85         # printed stud diameter (LEGO 4.8)
STUD_H = 1.8
PLATE_H = 3.2
TUBE_OD = 6.45        # underside tube of a 2x2 (LEGO 6.51)
TUBE_ID = 4.8
FIG_SPACE = 42        # standing minifig with hair ~ 40 mm

# ---------------- body ----------------------------------------------------
DRV_SO = 6.0          # driver standoff height (clears pins under the board)
DRV_REAR_GAP = 4.0    # driver to rear wall
BAY = 26.0            # wire bay in front of the driver
BODY_W = 96.0         # across (y)
BODY_L = WALL + DRV_REAR_GAP + DRIVER.w + BAY + WALL     # along (x) -> 123.4
BODY_L = math.ceil(BODY_L)                               # 124
BODY_H = FLOOR + DRV_SO + DRIVER.height + 4              # 40
X0, X1 = -BODY_L / 2, BODY_L / 2
DRV_CX = X0 + WALL + DRV_REAR_GAP + DRIVER.w / 2         # driver centre x
BOSS_IN = 4.5         # corner screw boss centre, in from the outer corner

# deck bolts: on the 10 mm grid, clear of the driver standoffs
DECK_BOLTS = [(DRV_CX + dx, dy) for dx in (-3 * DECK_PITCH, 3 * DECK_PITCH, 6 * DECK_PITCH)
              for dy in (-3 * DECK_PITCH, 3 * DECK_PITCH)]

# ---------------- cab ----------------------------------------------------
BRK_SO = 5.0
CAB_L, CAB_W = 86.0, 76.0          # outer walls
CX1 = X1                                                 # cab front flush with the grill
CX0 = CX1 - CAB_L                                        # behind it: the rear deck
CAB_CX = (CX0 + CX1) / 2
LEDGE_Z = FLOOR + BRK_SO + BREAKOUT.height + 4           # 29: seats rest here
SEAT_T = 3.0
CAB_H = LEDGE_Z + SEAT_T + FIG_SPACE + 3                 # 77 incl. roof rebate
ROOF_T = 3.0
CIN_L, CIN_W = CAB_L - 2 * WALL, CAB_W - 2 * WALL        # inside the cab
LIP = 1.2                                                # wall left beside the roof

# aerodynamic front: the windscreen leans back, the hood slopes up from the grill
SLANT_Z = LEDGE_Z + SEAT_T + 10                          # 42: windscreen starts leaning
SLANT_RUN = 20.0                                         # top of the windscreen sits this far back
SLANT_K = SLANT_RUN / (CAB_H - SLANT_Z)                  # x per z (about 30 degrees)
SLANT_HYP = math.hypot(1, SLANT_K)
NOSE_R = 8.0                                             # rounded corners: body and flange
CAB_R = 6.0                                              # rounded cab corners
BEND_R = 12.0                                            # smooth bend into the windscreen
WIN_R = 3.0                                              # rounded window corners


def cab_front(z):
    """x of the cab's outer front face at height z (cab coordinates)."""
    return CX1 - SLANT_K * max(0.0, z - SLANT_Z)


ROOF_X0 = CX0 + LIP + CLEAR
ROOF_X1 = cab_front(CAB_H) - LIP * SLANT_HYP - CLEAR
ROOF_CX = (ROOF_X0 + ROOF_X1) / 2

# ---------------- exhaust ------------------------------------------------
EX_D = 8.0
EX_S = -1                                                # right side (y sign)
EX_X, EX_Y = CX0 + 7, EX_S * (CAB_W / 2 + EX_D / 2 + 1)   # hugging the cab, at its rear corner

# roof add-ons (roof coordinates, on the stud grid): trap door front-left,
# dish towards the right like in the drawing
HATCH_X, HATCH_Y = 2 * STUD_P, 1.5 * STUD_P
DISH_X, DISH_Y = -2 * STUD_P, -1.5 * STUD_P
EX_TOP_ABOVE_ROOF = 28


# =========================================================================
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(x, y, z0, z1, d):
    return cq.Workplane().circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def peaked(w, z0, z1, ch):
    """Opening outline (u, z) with 45-degree top corners, so it prints without supports."""
    ch = min(ch, w / 2 - 1)
    return [(-w / 2, z0), (w / 2, z0), (w / 2, z1 - ch), (w / 2 - ch, z1),
            (-w / 2 + ch, z1), (-w / 2, z1 - ch)]


def hole_x(u, pts, depth=10, r=0):
    """Cutter through a wall facing x (front/back): pts are (y, z), centred at x=u."""
    h = cq.Workplane("YZ").polyline(pts).close().extrude(depth / 2, both=True)
    return (h.edges("|X").fillet(r) if r else h).translate((u, 0, 0))


def hole_y(u, pts, depth=10, r=0):
    """Cutter through a wall facing y (sides): pts are (x, z), centred at y=u."""
    h = cq.Workplane("XZ").polyline(pts).close().extrude(depth / 2, both=True)
    return (h.edges("|Y").fillet(r) if r else h).translate((0, u, 0))


def rrect(x0, x1, y0, y1, z0, z1, r):
    """Box with rounded vertical corners."""
    return box(x0, x1, y0, y1, z0, z1).edges("|Z").fillet(r)


def smooth_prism(pts, width, bend, r_bend, r_side):
    """Side profile extruded across, with a rounded bend and rounded side edges."""
    s = prism_y(pts, width)
    s = s.edges(cq.selectors.BoxSelector((bend[0] - 0.5, -200, bend[1] - 0.5),
                                         (bend[0] + 0.5, 200, bend[1] + 0.5))).fillet(r_bend)
    return s.faces(">Y or <Y").edges("not |X").fillet(r_side)


def prism_y(pts, width):
    """Side profile (x, z) extruded across the truck, centred on y=0."""
    return cq.Workplane("XZ").polyline(pts).close().extrude(width / 2, both=True)


def shift(pts, du):
    return [(p[0] + du, p[1]) for p in pts]


def studs(cx, cy, z, nx, ny, skip=()):
    pts = [(cx + (i - (nx - 1) / 2) * STUD_P, cy + (j - (ny - 1) / 2) * STUD_P)
           for i in range(nx) for j in range(ny) if (i, j) not in skip]
    return cq.Workplane().pushPoints(pts).circle(STUD_D / 2).extrude(STUD_H).translate((0, 0, z))


def anti_stud_2x2(h=PLATE_H):
    """Underside of a 2x2 LEGO plate: clicks onto studs. Open side down."""
    s = 2 * STUD_P - 0.2
    p = box(-s / 2, s / 2, -s / 2, s / 2, 0, h)
    p = p.cut(box(-s / 2 + 1.2, s / 2 - 1.2, -s / 2 + 1.2, s / 2 - 1.2, 0, h - 1.2))
    return p.union(cyl(0, 0, 0, h - 1.2, TUBE_OD)).cut(cyl(0, 0, 0, h - 1.2, TUBE_ID))


# =========================================================================
def body():
    b = rrect(X0, X1, -BODY_W / 2, BODY_W / 2, 0, BODY_H, NOSE_R)
    b = b.cut(box(X0 + WALL, X1 - WALL, -BODY_W / 2 + WALL, BODY_W / 2 - WALL, FLOOR, BODY_H))

    # corner screw bosses for the cab flange
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (BODY_L / 2 - BOSS_IN), sy * (BODY_W / 2 - BOSS_IN)
            b = b.union(cyl(x, y, 0, BODY_H, BOSS_D)).cut(cyl(x, y, BODY_H - 12, BODY_H, M3_TAP))

    # driver standoffs
    for hx, hy in DRIVER.holes():
        x, y = DRV_CX - DRIVER.w / 2 + hx, -DRIVER.h / 2 + hy
        b = b.union(cyl(x, y, 0, FLOOR + DRV_SO, BOSS_D)).cut(cyl(x, y, 1.0, FLOOR + DRV_SO, M3_TAP))

    # deck bolts
    for x, y in DECK_BOLTS:
        b = b.cut(cyl(x, y, -1, FLOOR + 1, M3_CLEAR))

    # front grill: vertical slots
    for i in range(11):
        y = -35 + i * 7
        b = b.cut(box(X1 - WALL - 1, X1 + 1, y - 2, y + 2, 8, BODY_H - 6))
    # side grill around the wire bay
    for x in (DRV_CX + DRIVER.w / 2 + 4 + i * 7 for i in range(3)):
        b = b.cut(box(x - 2, x + 2, -BODY_W / 2 - 1, BODY_W / 2 + 1, 8, BODY_H - 6))
    # big wire openings: two at the back (power + motors), one per side
    for y in (-20, 20):
        b = b.cut(hole_x(X0 + WALL / 2, shift(peaked(30, FLOOR, 25, 10), y)))
    for side in (-1, 1):
        b = b.cut(hole_y(side * (BODY_W / 2 - WALL / 2), shift(peaked(30, FLOOR, 22, 10), DRV_CX)))
    # light line: a thin groove all the way round
    gz = BODY_H - 4.5
    b = b.cut(rrect(X0 - 1, X1 + 1, -BODY_W / 2 - 1, BODY_W / 2 + 1, gz, gz + 1.2, NOSE_R + 1)
              .cut(rrect(X0 + 0.8, X1 - 0.8, -BODY_W / 2 + 0.8, BODY_W / 2 - 0.8, gz, gz + 1.2, NOSE_R - 0.8)))
    return b


def cab():
    yo = BODY_W / 2
    # flange = the whole body top, plus an ear under the exhaust socket
    c = rrect(X0, X1, -yo, yo, 0, FLOOR, NOSE_R)
    c = c.union(cyl(EX_X, EX_Y, 0, FLOOR, EX_D + 6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = c.cut(cyl(sx * (BODY_L / 2 - BOSS_IN), sy * (BODY_W / 2 - BOSS_IN), -1, FLOOR + 1, M3_CLEAR))
    # rear deck behind the cab: LEGO studs for cargo and add-ons
    nx = int((CX0 - 3 - (X0 + 3) - STUD_D) // STUD_P) + 1
    deck_cx = (X0 + 3 + CX0 - 3) / 2
    c = c.union(studs(deck_cx, 0, FLOOR, nx, 10))

    # walls, front leaning back
    zk = SLANT_Z - (WALL * SLANT_HYP - WALL) / SLANT_K
    outer = [(CX0, 0), (CX1, 0), (CX1, SLANT_Z), (cab_front(CAB_H), CAB_H), (CX0, CAB_H)]
    inner = [(CX0 + WALL, FLOOR), (CX1 - WALL, FLOOR), (CX1 - WALL, zk),
             (cab_front(CAB_H + 1) - WALL * SLANT_HYP, CAB_H + 1), (CX0 + WALL, CAB_H + 1)]
    c = c.union(smooth_prism(outer, CAB_W, (CX1, SLANT_Z), BEND_R, CAB_R))
    c = c.cut(smooth_prism(inner, CIN_W, (CX1 - WALL, zk), BEND_R - WALL, CAB_R - WALL))
    # roof rebate: the roof drops in and sits flush
    c = c.cut(rrect(CX0 + LIP, ROOF_X1 + CLEAR, -CAB_W / 2 + LIP, CAB_W / 2 - LIP, CAB_H - ROOF_T, CAB_H + 1,
                    CAB_R - LIP))
    # exhaust socket against the cab wall, standing on the flange ear
    c = c.union(cyl(EX_X, EX_Y, FLOOR, FLOOR + 12, EX_D + 4)).cut(cyl(EX_X, EX_Y, FLOOR, FLOOR + 13, EX_D + 0.4))
    # notch for the roof's exhaust ear
    ny0, ny1 = sorted((EX_S * (CAB_W / 2 - CAB_R), EX_S * (CAB_W / 2 + 1)))   # clears the rounded corner
    c = c.cut(box(EX_X - 5.5, EX_X + 5.5, ny0, ny1, CAB_H - ROOF_T, CAB_H + 1))

    # seat ledge: a ring with a sloped underside (prints without support)
    ring = (cq.Workplane().rect(CIN_L, CIN_W).workplane(offset=6).rect(CIN_L - 6, CIN_W - 6).loft()
            .translate((CAB_CX, 0, LEDGE_Z - 6)))
    c = c.union(box(CX0 + WALL, CX1 - WALL, -CIN_W / 2, CIN_W / 2, LEDGE_Z - 6, LEDGE_Z).cut(ring))

    # Pico board standoffs + wire slots beside its terminal rows
    for hx, hy in BREAKOUT.holes():
        x, y = CAB_CX - BREAKOUT.w / 2 + hx, -BREAKOUT.h / 2 + hy
        c = c.union(cyl(x, y, 0, FLOOR + BRK_SO, BOSS_D)).cut(cyl(x, y, 1.0, FLOOR + BRK_SO, M3_TAP))
    for s in (-1, 1):
        y = s * (BREAKOUT.h / 2 + 3.5)
        c = c.cut(box(CAB_CX - 33, CAB_CX + 33, y - 2.5, y + 2.5, -1, FLOOR + 1))
    # USB hole for the Pico at the back
    c = c.cut(hole_x(CX0 + WALL / 2, peaked(16, 11, 25, 4)))

    # windows above the seats
    wz0, wz1 = LEDGE_Z + SEAT_T + 8, CAB_H - ROOF_T - 5
    c = c.cut(hole_x(CX1 - SLANT_RUN / 2 - 1, peaked(CIN_W - 10, wz0, wz1, 18),
                     SLANT_RUN + 3 * WALL, WIN_R))                                 # windscreen
    c = c.cut(hole_x(CX0 + WALL / 2, peaked(30, wz0 + 6, wz1, 8), r=WIN_R))      # rear window
    for side in (-1, 1):
        u = side * (CAB_W / 2 - WALL / 2)
        c = c.cut(hole_y(u, shift(peaked(30, wz0, wz1, 8), CAB_CX - 16), r=WIN_R))
        xa, xb = CAB_CX + 4, CX1 - 8                 # front window follows the windscreen slope
        c = c.cut(hole_y(u, [(xa, wz0), (xb, wz0), (cab_front(wz1) - 7, wz1),
                             (xa + 8, wz1), (xa, wz1 - 8)], r=WIN_R))
    return c


def seats():
    l, w = CIN_L - 2 * CLEAR, CIN_W - 2 * CLEAR
    s = rrect(-l / 2, l / 2, -w / 2, w / 2, 0, SEAT_T, CAB_R - WALL + 0.5)
    s = s.union(studs(0, 0, SEAT_T, 9, 8))
    for x in (-l / 2, l / 2):                     # finger notches to lift it out
        s = s.cut(cyl(x, 0, -1, SEAT_T + 1, 12))
    return s


def roof():
    l, w = ROOF_X1 - ROOF_X0, CAB_W - 2 * LIP - 2 * CLEAR
    r = rrect(-l / 2, l / 2, -w / 2, w / 2, 0, ROOF_T, CAB_R - LIP - CLEAR).faces(">Z").edges().fillet(1.0)
    # ear that holds the top of the exhaust
    ex, ey = EX_X - ROOF_CX, EX_Y
    sy0, sy1 = sorted((EX_S * (w / 2 - 2), ey))
    r = r.union(box(ex - 5, ex + 5, sy0, sy1, 0, ROOF_T)).union(cyl(ex, ey, 0, ROOF_T, EX_D + 6))
    r = r.cut(cyl(ex, ey, -1, ROOF_T + 1, EX_D + 0.6))
    # trap door: 2x2-stud hole with a ledge the hatch rests on
    hx, hy = HATCH_X, HATCH_Y
    hs = 2 * STUD_P
    r = r.cut(box(hx - hs / 2 - CLEAR, hx + hs / 2 + CLEAR, hy - hs / 2 - CLEAR, hy + hs / 2 + CLEAR, 1.4, ROOF_T + 1))
    r = r.cut(box(hx - hs / 2 + 1.5, hx + hs / 2 - 1.5, hy - hs / 2 + 1.5, hy + hs / 2 - 1.5, -1, ROOF_T + 1))
    # studs, not on the trap door
    nx, ny = int((l - STUD_D - 1) // STUD_P) + 1, 9
    skip = {(i, j) for i in range(nx) for j in range(ny)
            if abs((i - (nx - 1) / 2) * STUD_P - hx) < hs / 2 + 2 and abs((j - (ny - 1) / 2) * STUD_P - hy) < hs / 2 + 2}
    return r.union(studs(0, 0, ROOF_T, nx, ny, skip))


def hatch():
    hs = 2 * STUD_P
    h = box(-hs / 2, hs / 2, -hs / 2, hs / 2, 0, ROOF_T - 1.4)
    return h.union(studs(0, 0, ROOF_T - 1.4, 2, 2))


def exhaust():
    """Printed lying down: a small flat on one side so it sits on the bed."""
    length = CAB_H - FLOOR + EX_TOP_ABOVE_ROOF
    p = cq.Workplane().circle(EX_D / 2).extrude(length)
    p = p.cut(box(-EX_D, EX_D, -EX_D, -EX_D / 2 + 0.6, -1, length + 1))
    p = p.union(cyl(0, 0, length - 6, length, EX_D + 3).cut(box(-9, 9, -9, -EX_D / 2 + 0.6, length - 7, length + 1)))
    return p.cut(cyl(0, 0, length - 20, length + 1, EX_D - 3))      # open top


def dish():
    """Printed rim down. Shallow bowl, boss on the back takes the mount's pin."""
    r, depth, t = 17.0, 6.0, 1.6
    f = r * r / (4 * depth)
    outer = [(x, x * x / (4 * f)) for x in [r * i / 12 for i in range(13)]]
    inner = [(x, x * x / (4 * f) + t) for x in [r * i / 12 for i in range(12, -1, -1)]]
    bowl = cq.Workplane("XZ").polyline(outer + inner).close().revolve(360, (0, 0, 0), (0, 1, 0))
    bowl = bowl.union(cyl(0, 0, -4, 0.5, 8)).cut(cyl(0, 0, -5, 0, 3.9))
    return bowl.union(cyl(0, 0, 0, depth + t, 2.4))   # feed horn, ends level with the rim


def dish_mount():
    m = anti_stud_2x2()
    m = m.union(cyl(0, 0, PLATE_H, PLATE_H + 9, 6))
    pin = cq.Workplane().circle(1.8).extrude(6).rotate((0, 0, 0), (1, 0, 0), 30).translate((0, 0, PLATE_H + 8))  # leans out to the right
    return m.union(pin)


def stud_test():
    """1x4 bar with studs 4.75 / 4.80 / 4.85 / 4.90: press a LEGO brick on each."""
    b = box(-16, 16, -4, 4, 0, PLATE_H)
    for i, d in enumerate((4.75, 4.80, 4.85, 4.90)):
        b = b.union(cyl(-12 + i * 8, 0, PLATE_H, PLATE_H + STUD_H, d))
    return b.cut(box(-17, -15, -1, 1, PLATE_H - 0.6, PLATE_H + 1))   # notch marks the 4.75 end


PARTS = {   # name: (builder, colour, how it sits in the assembled truck)
    "body": (body, "red", (0, 0, 0)),
    "cab": (cab, "black", (0, 0, BODY_H)),
    "seats": (seats, "red", (CAB_CX, 0, BODY_H + LEDGE_Z)),
    "roof": (roof, "black", (ROOF_CX, 0, BODY_H + CAB_H - ROOF_T)),
    "hatch": (hatch, "red", (ROOF_CX + HATCH_X, HATCH_Y, BODY_H + CAB_H - ROOF_T + 1.4)),
    "exhaust": (exhaust, "red", (EX_X, EX_Y, BODY_H + FLOOR)),
    "dish_mount": (dish_mount, "black", (ROOF_CX + DISH_X, DISH_Y, BODY_H + CAB_H)),
    "stud_test": (stud_test, "black", None),
    "dish": (dish, "red", None),
}

# STL files come out ready to print: exhaust lies on its flat, dish rim down
PRINT_FLIP = {"exhaust": 90, "dish": 180}


def main():
    here = Path(__file__).parent
    out = here / "stl"
    out.mkdir(exist_ok=True)
    built = {}
    for name, (fn, colour, _) in PARTS.items():
        part = fn()
        built[name] = part
        if name in PRINT_FLIP:          # turn into its print orientation
            part = part.rotate((0, 0, 0), (1, 0, 0), PRINT_FLIP[name])
        cq.exporters.export(part, str(out / f"{name}.stl"), tolerance=0.05, angularTolerance=0.1)
        bb = part.val().BoundingBox()
        print(f"{name:11s} {colour:6s} {bb.xlen:6.1f} x {bb.ylen:5.1f} x {bb.zlen:5.1f} mm")
    print(f"truck: {BODY_L:g} x {BODY_W:g} footprint, {BODY_H + CAB_H:g} mm tall (roof), "
          f"deck bolts at {[(round(x, 1), y) for x, y in DECK_BOLTS]}")
    return built


if __name__ == "__main__":
    main()
