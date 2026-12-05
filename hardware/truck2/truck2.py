"""Electronics box, version 2: the rover truck from the kid's second design
(design-sheet.webp). Rebuilt in CadQuery with real sizes; the Hunyuan 3D model
(view-34-hunyuan.glb) was only the visual reference.

    .venv-cad/bin/python hardware/truck2/truck2.py     # writes stl/*.stl

Stack, bottom to top (same idea as truck v1, which worked):
  BODY  (black)  chassis: corner fenders, the bumper set back between them with
                 headlight pods, camera, light bar and grill. Bolts to the deck
                 grid with M3. The MDD20A sits inside on 4 standoffs.
  SHELF (black)  flat plate for the Pico board, screwed to 4 posts inside the body
                 just above the driver (the board pokes up into the cab).
  CAB   (black)  bevelled flange on the body, a short lower box with a bevelled top,
                 then the upper cab stepping in and leaning in, open windows.
                 Seats rest on ledges inside.
  SEATS (red)    LEGO-stud plate for the minifig crew. Lifts out.
  ROOF  (black)  hex grille, LEGO studs at the back, light bar at the front.
  Trim, pressed or glued into shallow recesses, printed flat:
    red:    side stripes, front light bar, corner vent blocks, rear bumper,
            exhaust pole, dish
    yellow: side badges, rear grille, handles, roof rail, pole collar

Every part is built where it sits on the assembled truck; PRINT_ROT turns it to
its print orientation. Every part prints without supports.
Coordinates: x forward, y to the left, z up, mm, origin = body centre on the deck.
"""

import math
import sys
from pathlib import Path

import cadquery as cq
from shapely.geometry import LineString, MultiPolygon, Polygon, box as sbox

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "mount"))
from boards import BREAKOUT, DRIVER          # noqa: E402
from deck import PITCH as DECK_PITCH         # noqa: E402
import truck as v1                           # noqa: E402  helpers, dish, stud test
from truck import box, cyl, peaked, hole_x, hole_y, STUD_P, STUD_D, STUD_H, PLATE_H   # noqa: E402

# ---------------- print and hardware --------------------------------------
WALL, FLOOR, CLEAR = 2.4, 3.0, 0.3
M3_CLEAR, BOSS_D = 3.4, 7.0
NUT_AF, NUT_T = 5.5, 2.4                             # M3 nut: across flats, thick
NUT_SLOT = (NUT_AF + 0.25, NUT_T + 0.25)             # side slot a nut slides into
INLAY_T, INLAY_DEPTH, INLAY_CLEAR = 1.6, 1.2, 0.0    # trim printed in place (multi-colour), 0.4 mm proud
PIN_D, PIN_HOLE, PIN_L = 2.9, 3.2, 3.0               # handle pins

# ---------------- body (chassis) ------------------------------------------
DRV_SO, DRV_REAR_GAP = 6.0, 4.0
BODY_L, BODY_W, BODY_C = 124.0, 116.0, 14.0           # C = corner chamfer
X0, X1 = -BODY_L / 2, BODY_L / 2
YS = BODY_W / 2
RECESS, RECESS_W = 5.0, 27.0                          # bumper set back between the fenders
XF = X1 - RECESS                                      # bumper face
CAB_Z0 = FLOOR + DRV_SO + DRIVER.height + 4           # 40: the Pico shelf, just above the driver
SINK = 10.0                                           # cab flange sits this far above the shelf
BODY_H = CAB_Z0 + SINK                                # 50
DRV_CX = X0 + WALL + DRV_REAR_GAP + DRIVER.w / 2
DECK_BOLTS = [(DRV_CX + dx, dy) for dx in (-3 * DECK_PITCH, 3 * DECK_PITCH, 5 * DECK_PITCH)
              for dy in (-3 * DECK_PITCH, 3 * DECK_PITCH)]
CORNER_SCREWS = [(sx * 42.0, sy * 51.0) for sx in (-1, 1) for sy in (-1, 1)]

# ---------------- cab -----------------------------------------------------
FL_T, FL_BEVEL = 6.0, 4.0                             # flange: thickness, bevel on its edge
BRK_SO = 5.0
CX0, CX1, CAB_W, CAB_C = -48.0, 48.0, 88.0, 9.0       # lower box
STEP = 3.0                                            # upper cab steps in by this (45-degree bevel)
LEDGE_Z = FLOOR + BRK_SO + BREAKOUT.height + 4        # 29: top of the lower box, seats here
SEAT_T, FIG_SPACE, ROOF_T = 3.0, 34.0, 3.0            # seated minifig ~ 30 mm over the studs
CAB_H = LEDGE_Z + SEAT_T + FIG_SPACE + ROOF_T         # 69
LEAN_F, LEAN_S = 14.0, 6.0                            # upper cab leans in: windscreen, each side
LIP = 1.2
CAB_CX = 0.0
SHELF_X0, SHELF_X1, SHELF_W = -38.0, 38.0, 97.0       # Pico shelf
SHELF_POSTS = [(x, sy * 44.5) for x in (-30.0, 25.0) for sy in (-1, 1)]

# exhaust pole at the back right, through a bracket on the cab's back wall
EX_D = 8.0
EX_X, EX_Y = CX0 - 5, -27.0
EX_TOP = CAB_H + 24                                   # above the shelf
BRACKET_Z = 42.0
USB_W, USB_Z0, USB_Z1 = 13.0, 17.0, 27.5              # cab coordinates; Pico USB sits at ~22.5


# =========================================================================
# octagons: (x0, x1, w, c) = a rectangle with 45-degree corner chamfers
def opts(o):
    x0, x1, w, c = o
    h = w / 2
    return [(x0 + c, -h), (x1 - c, -h), (x1, -h + c), (x1, h - c), (x1 - c, h), (x0 + c, h), (x0, h - c), (x0, -h + c)]


def shrink(o, d):
    x0, x1, w, c = o
    return (x0 + d, x1 - d, w - 2 * d, max(0.5, c - d * (2 - math.sqrt(2))))


def prism(pts, z0, z1):
    return cq.Workplane().polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0))


def oprism(o, z0, z1):
    return prism(opts(o), z0, z1)


def oloft(o0, z0, o1, z1):
    return (cq.Workplane().workplane(offset=z0).polyline(opts(o0)).close()
            .workplane(offset=z1 - z0).polyline(opts(o1)).close().loft(ruled=True))


CAB_O = (CX0, CX1, CAB_W, CAB_C)
BASE_O = shrink(CAB_O, STEP)                          # upper cab, bottom
TOP_O = (BASE_O[0], BASE_O[1] - LEAN_F, BASE_O[2] - 2 * LEAN_S, BASE_O[3] - 1)
SEAT_O = shrink(shrink(TOP_O, WALL), CLEAR)
ROOF_O = shrink(TOP_O, LIP + CLEAR)


def upper_o(z):
    """Upper-cab outline at height z (cab coordinates)."""
    k = (z - LEDGE_Z) / (CAB_H - LEDGE_Z)
    return tuple(a + (b - a) * k for a, b in zip(BASE_O, TOP_O))


def body_pts():
    """Body outline from above: chamfered corners, bumper set back between the fenders."""
    c, f = BODY_C, RECESS_W + RECESS
    return [(X0 + c, -YS), (X1 - c, -YS), (X1, -YS + c), (X1, -f), (XF, -RECESS_W), (XF, RECESS_W),
            (X1, f), (X1, YS - c), (X1 - c, YS), (X0 + c, YS), (X0, YS - c), (X0, -YS + c)]


def inset(pts, d):
    return list(Polygon(pts).buffer(-d, join_style="mitre").exterior.coords)[:-1]


# ---------------- flat shapes in a wall ---------------------------------------
def spoly(p):
    return [tuple(q) for q in list(p.exterior.coords)[:-1]]


def side_slab(pts, y0, y1):
    """Profile (x, z) as a slab between y0 and y1."""
    s = cq.Workplane("XZ").polyline(pts).close().extrude((y1 - y0) / 2, both=True)
    return s.translate((0, (y0 + y1) / 2, 0))


def front_slab(pts, x0, x1):
    """Profile (y, z) as a slab between x0 and x1."""
    s = cq.Workplane("YZ").polyline(pts).close().extrude((x1 - x0) / 2, both=True)
    return s.translate(((x0 + x1) / 2, 0, 0))


def rounded(poly, r):
    return poly.buffer(-r, join_style="mitre").buffer(r, join_style="round", quad_segs=6)


def grow(pts, d):
    return spoly(Polygon(pts).buffer(d, join_style="mitre"))


def slot(xa, za, xb, zb, w):
    """Slanted slot from (xa, za) to (xb, zb), w wide (measured across)."""
    return [(xa - w / 2, za), (xa + w / 2, za), (xb + w / 2, zb), (xb - w / 2, zb)]


def vee(w, z0, z1, ch):
    """Window outline (u, z) with the angled corners at the bottom."""
    return [(-w / 2 + ch, z0), (w / 2 - ch, z0), (w / 2, z0 + ch), (w / 2, z1), (-w / 2, z1), (-w / 2, z0 + ch)]


def nut_pocket(x, y, z0):
    """Hex pocket for an M3 nut, opening downwards from z0."""
    return (cq.Workplane().polygon(6, NUT_AF / math.cos(math.pi / 6) + 0.3).extrude(NUT_T + 0.2)
            .translate((x, y, z0 - 0.01)))


def nut_slot(x, y, z_top, dx):
    """Slot for an M3 nut in a post, top at z_top, open towards dx (+1 / -1 along x)."""
    w, t = NUT_SLOT
    return box(*sorted((x - dx * w / 2, x + dx * 8)), y - w / 2, y + w / 2, z_top - t, z_top)


def ycyl(x, z, y0, y1, d):
    """Round hole / pin along y at (x, z), from y0 to y1."""
    a, b = sorted((y0, y1))
    return cq.Workplane("XZ").center(x, z).circle(d / 2).extrude((b - a) / 2, both=True).translate((0, (a + b) / 2, 0))


def round_path(pts, r):
    """Polyline with its inner corners rounded (sampled arcs)."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        def towards(p, q, d):
            L = math.dist(p, q)
            return (p[0] + (q[0] - p[0]) * d / L, p[1] + (q[1] - p[1]) * d / L)
        p1, p2 = towards(b, a, r), towards(b, c, r)
        for i in range(9):
            t = i / 8
            out.append(tuple((1 - t) ** 2 * p1[k] + 2 * (1 - t) * t * b[k] + t * t * p2[k] for k in (0, 1)))
    out.append(pts[-1])
    return out


# ---------------- wheel fenders --------------------------------------------
# The rover, measured (MR-006). Same coordinates as the truck: deck top z=0, the
# truck's front at the deck's front edge. The axles are taken centred on the deck.
DECK_L, DECK_HW = 385.0, 60.5
DECK_CX = X1 - DECK_L / 2                             # deck centre: -130.5
WHEEL_D, WHEEL_IN, WHEEL_OUT = 125.0, DECK_HW + 25.0, 150.0   # wheel inner/outer face from the centre line
WHEEL_TOP, WHEEL_UP = -12.0, 25.0                     # wheel top vs deck top: at rest, pushed right up
WHEELBASE = 330.0
AXLES_X = [DECK_CX + d for d in (-WHEELBASE / 2, 0.0, WHEELBASE / 2)]
AXLE_Z = WHEEL_TOP - WHEEL_D / 2                      # -74.5 at rest, rises by WHEEL_UP - WHEEL_TOP

FEN_IN, FEN_OUT = DECK_HW + 0.5, WHEEL_OUT + 6.0      # inner edge, outer face
FEN_T = 2.4
FEN_AXLE = AXLES_X[-1]                                # only the front wheels, beside the cab
WHEEL_LIFT = WHEEL_UP - WHEEL_TOP                     # how far a wheel can rise: 37
FEN_R = WHEEL_D / 2 + 8.0                             # 8 mm clear of the wheel through its full travel
FEN_BAND = 16.0                                       # depth of the arch
FEN_Z0 = -30.0                                        # the arch comes down to here, front and back
FEN_TIE_X = (-20.0, 22.0)                             # 2 bolts into the truck body side


def fen_clear():
    """(x, z) region the wheel can be in, plus clearance: a stadium."""
    from shapely.geometry import Point
    a = Point(FEN_AXLE, AXLE_Z).buffer(FEN_R, quad_segs=32)
    return a.union(Point(FEN_AXLE, AXLE_Z + WHEEL_LIFT).buffer(FEN_R, quad_segs=32)).convex_hull


def fen_outline():
    return fen_clear().buffer(FEN_BAND, quad_segs=32).intersection(sbox(-500, FEN_Z0, 500, 500))


def fen_band():
    return fen_outline().difference(fen_clear())


def fen_ties():
    """Bolt points: halfway up the band at FEN_TIE_X."""
    out = []
    for x in FEN_TIE_X:
        dx = x - FEN_AXLE
        z_top = AXLE_Z + WHEEL_LIFT + math.sqrt(FEN_R ** 2 - dx ** 2)
        out.append((x, z_top + FEN_BAND / 2))
    return out


def polys(geom):
    gs = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    return [g.simplify(0.05) for g in gs if g.area > 2]


def fen_stripe(g=0.0):
    """Red stripe following the arch, a little outside the middle of the band."""
    ring = LineString(list(fen_clear().buffer(FEN_BAND * 0.62, quad_segs=32).exterior.coords))
    return ring.buffer(1.6 + g, cap_style="flat").intersection(sbox(-500, FEN_Z0 + 14, 500, 500))


def fen_marker(g=0.0):
    """Yellow marker light low on the front of the arch."""
    x = FEN_AXLE + FEN_R + FEN_BAND / 2 - 1
    return rounded(Polygon([(x - 4, FEN_Z0 + 3), (x + 4, FEN_Z0 + 3), (x + 4, FEN_Z0 + 11), (x - 4, FEN_Z0 + 11)]),
                   1.5).buffer(g, join_style="mitre")


def fen_vents():
    """Slanted slots low on the back of the arch."""
    x = FEN_AXLE - FEN_R - FEN_BAND / 2
    return [slot(x + d - 2, FEN_Z0 + 4, x + d + 2, FEN_Z0 + 13, 1.8) for d in (-4, 0, 4)]


# --- front (on the set-back bumper face) and corner fender blocks
POD_Y, POD_Z, POD_R, POD_OUT = 18.5, 36.0, 8.0, 4.0
CAM_Z, CAM_S = 27.0, 14.0
BAR = [(-10.0, 44.0), (10.0, 44.0), (10.0, 47.5), (-10.0, 47.5)]  # (y, z) red light bar
TOW_Y, TOW_Z = 12.0, 9.0
CORNER = [(33.5, 2.5), (42.5, 2.5), (42.5, 14.0), (33.5, 14.0)]   # (|y|, z) red vent block on each fender
BUMPER = [(-26.0, 2.0), (26.0, 2.0), (26.0, 5.0), (22.0, 8.0), (-22.0, 8.0), (-26.0, 5.0)]   # rear, (y, z)
# rear grille on the cab's back wall (cab coordinates): a trapezoid with bars
GRILLE = [(-19.0, 39.0), (19.0, 39.0), (15.0, 53.0), (-15.0, 53.0)]


def pod_pts(cy):
    return [(cy + POD_R * math.cos(math.radians(a)), POD_Z + POD_R * math.sin(math.radians(a)))
            for a in range(90, 450, 60)]          # pointy top and bottom: prints without support


def corner_pts(s):
    return [(s * y, z) for y, z in CORNER]


def corner_slots(s):
    return [slot(s * y - 1.2, 4.5, s * y + 1.2, 12, 1.6) for y in (35.8, 38.0, 40.2)]


# =========================================================================
def body():
    b = prism(body_pts(), 0, BODY_H).edges("|Z").fillet(1.5).faces("<Z").chamfer(0.6)
    b = b.cut(prism(inset(body_pts(), WALL), FLOOR, BODY_H + 1))

    for x, y in CORNER_SCREWS:                       # posts for the cab's flange screws
        b = b.union(cyl(x, y, 0, BODY_H, BOSS_D)).union(box(x - 2, x + 2, *sorted((y, math.copysign(YS - 1, y))), 0, BODY_H))
        b = b.cut(cyl(x, y, BODY_H - 12, BODY_H + 1, M3_CLEAR))
        b = b.cut(nut_slot(x, y, BODY_H - 2.7, -1 if x > 0 else 1))   # M3x12 through the flange
    for x, y in SHELF_POSTS:                         # posts for the Pico shelf
        b = b.union(cyl(x, y, 0, CAB_Z0, BOSS_D)).cut(cyl(x, y, CAB_Z0 - 10, CAB_Z0 + 1, M3_CLEAR))
        b = b.cut(nut_slot(x, y, CAB_Z0 - 1.8, 1))                    # M3x8 through the shelf
    for hx, hy in DRIVER.holes():                    # driver standoffs
        x, y = DRV_CX - DRIVER.w / 2 + hx, -DRIVER.h / 2 + hy
        b = b.union(cyl(x, y, 0, FLOOR + DRV_SO, BOSS_D)).cut(cyl(x, y, -1, FLOOR + DRV_SO + 1, M3_CLEAR))
        b = b.cut(nut_pocket(x, y, 0))                                # M3x10, nut under the floor
    for x, y in DECK_BOLTS:
        b = b.cut(cyl(x, y, -1, FLOOR + 1, M3_CLEAR))

    # --- sides (behind the fenders): bolts that tie the front fender pieces on
    for sd in (-1, 1):
        for x, z in fen_ties():
            b = b.cut(ycyl(x, z, sd * (YS - WALL - 1), sd * (YS + 1), M3_CLEAR))

    # --- front: pods, camera housing, light bar, grill, tow handle, corner blocks
    for s in (-1, 1):
        b = b.cut(cq.Workplane("YZ").center(s * TOW_Y, TOW_Z).circle(PIN_HOLE / 2).extrude(8)
                  .translate((XF - 6, 0, 0)))                   # tow handle pins
        b = b.cut(front_slab(grow(corner_pts(s), INLAY_CLEAR), X1 - INLAY_DEPTH, X1 + 1))
        for sl in corner_slots(s):
            b = b.cut(hole_x(X1 - WALL / 2, sl))
        b = b.cut(front_slab(grow(corner_pts(s), INLAY_CLEAR), X0 - 1, X0 + INLAY_DEPTH))   # rear corners too
        for sl in corner_slots(s):
            b = b.cut(hole_x(X0 + WALL / 2, sl))
    h0, h1 = CAM_Z - CAM_S / 2, CAM_Z + CAM_S / 2
    cam = side_slab([(XF - 1, h0 - 4.5), (XF - 1, h1), (XF + 3.5, h1), (XF + 3.5, h0)], -CAM_S / 2, CAM_S / 2)
    b = b.union(cam.edges("|X").fillet(1.5))
    b = b.union(cq.Workplane("YZ").center(0, CAM_Z).circle(4.8).extrude(1.5).translate((XF + 3.4, 0, 0)))
    b = b.cut(cq.Workplane("YZ").center(0, CAM_Z).circle(3.2).extrude(12).translate((XF - 6, 0, 0)))  # lens
    b = b.cut(front_slab(grow(BAR, INLAY_CLEAR), XF - INLAY_DEPTH, XF + 1))
    for y in (-18.5, -5.5, 5.5, 18.5):               # lower grill: wires and air
        b = b.cut(hole_x(XF - WALL / 2, [(p[0] + y, p[1]) for p in peaked(7, 3.5, 13.5, 2)], r=0.8))

    # --- back: big openings for the battery and motor wires, slot rows, red bumper
    for y in (-20, 20):
        b = b.cut(hole_x(X0 + WALL / 2, [(p[0] + y, p[1]) for p in peaked(28, 10, 30, 9)], r=2))
    for z in (34.0, 38.5, 43.0):
        for y0, y1 in ((-30, -14), (-11, 11), (14, 30)):
            b = b.cut(hole_x(X0 + WALL / 2, [(y0, z), (y1, z), (y1, z + 2), (y0, z + 2)], r=0.8))
    b = b.cut(front_slab(grow(BUMPER, INLAY_CLEAR), X0 - 1, X0 + INLAY_DEPTH))
    return b


def cab_local():
    fz0, fz1 = SINK, SINK + FL_T
    # flange: the body outline with a wide bevel on top
    flange = prism(body_pts(), fz0, fz1).faces(">Z").chamfer(FL_BEVEL).edges("|Z").fillet(1.5)
    outer = (flange.union(oprism(CAB_O, fz0, LEDGE_Z - STEP))
             .union(oloft(CAB_O, LEDGE_Z - STEP, BASE_O, LEDGE_Z))          # bevelled top of the lower box
             .union(oloft(BASE_O, LEDGE_Z, TOP_O, CAB_H)))                  # upper cab, leaning in
    inner = (oprism(shrink(CAB_O, WALL), fz0 - 1, LEDGE_Z - STEP)
             .union(oloft(shrink(CAB_O, WALL), LEDGE_Z - STEP, shrink(BASE_O, WALL), LEDGE_Z))
             .union(oloft(shrink(BASE_O, WALL), LEDGE_Z, shrink(TOP_O, WALL), CAB_H))
             .union(oprism(shrink(TOP_O, WALL), CAB_H - 0.01, CAB_H + 1)))
    c = outer.cut(inner)
    # seat ledges on the sides and the back, sloped underneath; open at the front
    zl = LEDGE_Z - 14
    opening = (SEAT_O[0] + 4, CAB_O[1] - WALL + 0.5, SEAT_O[2] - 8, 4.0)
    slab = inner.intersect(box(-80, 80, -80, 80, zl, LEDGE_Z))
    c = c.union(slab.cut(oloft(shrink(CAB_O, WALL), zl, opening, LEDGE_Z)))
    # roof rebate: the roof drops in onto a 1.2 mm ledge
    c = c.cut(oprism(shrink(TOP_O, LIP), CAB_H - ROOF_T, CAB_H + 1))
    for x, y in CORNER_SCREWS:
        c = c.cut(cyl(x, y, fz0 - 1, fz1 + 1, M3_CLEAR))
    for s in (-1, 1):                                 # pin holes for the side handles
        for x in (-18, 18):
            c = c.cut(cyl(x, s * 52, fz0 - 1, fz1 + 1, PIN_HOLE))

    # lower box: two groups of slanted vents at the front
    for s in (-1, 1):
        for y in (16, 21, 26, 31):
            c = c.cut(hole_x(CX1 - WALL / 2, slot(s * y - 2 * s, fz1 + 1.5, s * y + 2 * s, LEDGE_Z - STEP - 1.5, 2.2)))

    # windows: plain openings. A big raked windscreen, three per side
    wz0, wz1 = LEDGE_Z + SEAT_T + 2, CAB_H - 8
    zm = (wz0 + wz1) / 2

    def fx(z):
        return upper_o(z)[1]

    c = c.cut(hole_x(fx(zm) - WALL / 2, vee(50, wz0, wz1, 8), 18, r=2.0))
    for s in (-1, 1):
        u = s * (upper_o(zm)[2] / 2 - WALL / 2)
        for xa, xb in ((-37, -25), (-21, -9)):
            c = c.cut(hole_y(u, [(p[0] + (xa + xb) / 2, p[1]) for p in vee(xb - xa, wz0, wz1, 3)], 16, r=1.5))
        c = c.cut(hole_y(u, [(-2, wz0), (fx(wz0) - 8, wz0), (fx(wz1) - 8, wz1), (-5, wz1), (-5, wz0 + 3)], 16, r=1.5))

    # micro-USB of the Pico (USB end of the board towards the back): room for the plug's moulding
    c = c.cut(hole_x(CX0 + WALL / 2, [(-USB_W / 2, USB_Z0), (USB_W / 2, USB_Z0), (USB_W / 2, USB_Z1),
                                      (-USB_W / 2, USB_Z1)], r=1.5))
    # rear grille recess with bars between slots
    xr = BASE_O[0]
    c = c.cut(front_slab(grow(GRILLE, INLAY_CLEAR), xr - 1, xr + INLAY_DEPTH))
    for y in grille_bars():
        c = c.cut(box(xr - 1, xr + WALL + 1, y - 1.2, y + 1.2, GRILLE[0][1] + 2.5, GRILLE[2][1] - 2.5))

    # exhaust: socket on the flange + bracket (45-degree wedge) on the back wall
    c = c.union(cyl(EX_X, EX_Y, fz1, fz1 + 12, EX_D + 4))
    wedge = side_slab([(xr + 0.5, BRACKET_Z - 16), (xr + 0.5, BRACKET_Z + 5), (EX_X - 6.5, BRACKET_Z + 5),
                       (EX_X - 6.5, BRACKET_Z - 1)], EX_Y - 4.5, EX_Y + 4.5)
    c = c.union(wedge.edges("|X").fillet(1.2))
    c = c.cut(cyl(EX_X, EX_Y, fz1, CAB_H + 1, EX_D + 0.4))
    return c


def grille_bars():
    return [-12.0 + 4 * i for i in range(7)]


def cab():
    return cab_local().translate((0, 0, CAB_Z0))


def shelf():
    """Flat plate for the Pico board, screwed onto 4 posts just above the driver."""
    s = box(SHELF_X0, SHELF_X1, -SHELF_W / 2, SHELF_W / 2, 0, FLOOR).edges("|Z").fillet(3)
    for x, y in SHELF_POSTS:
        s = s.cut(cyl(x, y, -1, FLOOR + 1, M3_CLEAR))
    for hx, hy in BREAKOUT.holes():                 # board standoffs
        x, y = CAB_CX - BREAKOUT.w / 2 + hx, -BREAKOUT.h / 2 + hy
        s = s.union(cyl(x, y, 0, FLOOR + BRK_SO, BOSS_D)).cut(cyl(x, y, -1, FLOOR + BRK_SO + 1, M3_CLEAR))
        s = s.cut(nut_pocket(x, y, 0))                                # M3x10, nut under the shelf
    for sy in (-1, 1):                              # wire slots beside both terminal rows
        y = sy * (BREAKOUT.h / 2 + 3.5)
        s = s.cut(box(CAB_CX - 33, CAB_CX + 33, y - 2.5, y + 2.5, -1, FLOOR + 1))
    s = s.cut(box(SHELF_X1 - 10, SHELF_X1 + 1, -6, 6, -1, FLOOR + 1))    # wires down to the driver, between the standoffs
    return s.translate((0, 0, CAB_Z0))


def seats():
    s = oprism(SEAT_O, 0, SEAT_T).edges("|Z").fillet(1.5)
    s = s.union(v1.studs((SEAT_O[0] + SEAT_O[1]) / 2, 0, SEAT_T, 8, 7))
    for x in (SEAT_O[0], SEAT_O[1]):                  # finger notches to lift it out
        s = s.cut(cyl(x, 0, -1, SEAT_T + 1, 12))
    return s.translate((0, 0, CAB_Z0 + LEDGE_Z))


def roof():
    r = oprism(ROOF_O, 0, ROOF_T).edges("|Z").fillet(1.5).faces(">Z").edges().fillet(0.8)
    x0, x1, w, _ = ROOF_O
    # hex grille over most of the roof
    d = 8.6
    pts = []
    for j in range(-6, 7):
        for i in range(-9, 10):
            x, y = (i + (j % 2) / 2) * d, j * d * math.sqrt(3) / 2
            if x0 + 18 < x - 4 and x + 4 < x1 - 14 and abs(y) + 4 < w / 2 - 4:
                pts.append((x, y))
    r = r.cut(cq.Workplane().pushPoints(pts).polygon(6, 8.0).extrude(ROOF_T + 2).translate((0, 0, -1)))
    r = r.union(v1.studs(x0 + 8.5, 0, ROOF_T, 2, 7))               # 2 rows of studs at the back
    # light bar at the front, roof rail pins behind it
    bar = box(x1 - 7.0, x1 - 2.5, -20, 20, ROOF_T - 0.5, ROOF_T + 4).edges("|X or |Y").fillet(1.2)
    r = r.union(bar).cut(box(x1 - 3.5, x1, -17, 17, ROOF_T + 1.2, ROOF_T + 2.8))
    for y in (-RAIL_SPAN / 2, RAIL_SPAN / 2):
        r = r.cut(cyl(RAIL_X, y, -1, ROOF_T + 1, PIN_HOLE))
    return r.translate((0, 0, CAB_Z0 + CAB_H - ROOF_T))


RAIL_X, RAIL_SPAN = ROOF_O[1] - 11.0, 40.0
DISH_X, DISH_Y = ROOF_O[0] + 8.5, 12.0               # 2x2 mount on the rear studs, leaning out left


# ---------------- trim -------------------------------------------------------
def side_inlay(poly, y_face, out, dots=(), t=INLAY_T):
    """Trim plate in a recess on a face looking +y (out=1) or -y (out=-1), t - 1.2 mm proud."""
    a = y_face - out * INLAY_DEPTH
    p = side_slab(spoly(poly), *sorted((a, a + out * t)))
    for x, z in dots:
        p = p.union(cq.Workplane("XZ").center(x, z).circle(1.3).extrude(0.3, both=True)
                    .translate((0, a + out * (INLAY_T + 0.3), 0)))
    return p


def front_inlay(pts, x_face, out, dots=()):
    """Trim plate in a recess on a face looking +x (out=1) or -x (out=-1)."""
    a = x_face - out * INLAY_DEPTH
    p = front_slab(pts, *sorted((a, a + out * INLAY_T)))
    for y, z in dots:
        p = p.union(cq.Workplane("YZ").center(y, z).circle(1.1).extrude(0.3, both=True)
                    .translate((a + out * (INLAY_T + 0.3), 0, 0)))
    return p


def corner_block(s, out):
    def build():
        x = X1 if out > 0 else X0
        p = front_inlay(corner_pts(s), x, out)
        for sl in corner_slots(s):
            p = p.cut(hole_x(x, sl, 8))
        return p
    return build


def pods():
    """Yellow headlight pods, two light slashes each."""
    out = None
    for s_ in (-1, 1):
        pod = front_slab(pod_pts(s_ * POD_Y), XF, XF + POD_OUT).edges("|X").fillet(1.0)
        for d in (-2.4, 2.4):
            y = s_ * POD_Y + d
            pod = pod.cut(front_slab(slot(y - 1.4 * s_, POD_Z - 5, y + 1.4 * s_, POD_Z + 5, 1.8),
                                     XF + POD_OUT - 2, XF + POD_OUT + 1))
        out = pod if out is None else out.union(pod)
    return out


def merged(*builders):
    def build():
        out = None
        for fn in builders:
            p = fn()
            out = p if out is None else out.union(p)
        return out
    return build


def front_bar():
    return front_inlay(BAR, XF, 1, dots=[(-7.5, 45.75), (7.5, 45.75)])


def rear_bumper():
    return front_inlay(BUMPER, X0, -1)


def rear_grille():
    xr = BASE_O[0]
    g = front_inlay(spoly(rounded(Polygon(GRILLE), 1.5)), xr, -1)
    for y in grille_bars():
        g = g.cut(box(xr - 3, xr + 3, y - 1.2, y + 1.2, GRILLE[0][1] + 2.5, GRILLE[2][1] - 2.5))
    return g.translate((0, 0, CAB_Z0))


def handle_shape(span, h=10.0, t=4.0):
    """Standing U: span along x, legs down to z=0, pins below."""
    u = box(-span / 2 - t / 2, span / 2 + t / 2, -t / 2, t / 2, 0, h)
    u = u.cut(box(-span / 2 + t / 2, span / 2 - t / 2, -t, t, -1, h - t))
    try:
        u = u.edges("|Y").fillet(1.2)
    except Exception:
        pass
    for x in (-span / 2, span / 2):
        u = u.union(cyl(x, 0, -PIN_L, 0.01, PIN_D))
    return u


def handle(span, x, y, z, rot=0):
    def build():
        return handle_shape(span).rotate((0, 0, 0), (0, 0, 1), rot).translate((x, y, z))
    return build


def tow_handle():
    h = handle_shape(2 * TOW_Y).rotate((0, 0, 0), (0, 0, 1), 90).rotate((0, 0, 0), (0, 1, 0), 90)
    return h.translate((XF, 0, TOW_Z))


def pole():
    """Exhaust pole, printed lying on its flat."""
    length = EX_TOP - SINK - FL_T
    p = cq.Workplane().circle(EX_D / 2).extrude(length)
    p = p.union(cyl(0, 0, length - 5, length, EX_D + 2.5).faces(">Z").edges().chamfer(0.8))
    p = p.cut(box(-9, 9, -9, -EX_D / 2 + 0.6, -1, length + 1))
    return p.translate((EX_X, EX_Y, CAB_Z0 + SINK + FL_T))


def collar():
    c = cyl(0, 0, 0, 5, EX_D + 4).cut(cyl(0, 0, -1, 6, EX_D + 0.4))
    return c.faces(">Z or <Z").edges().chamfer(0.5).translate((EX_X, EX_Y, CAB_Z0 + BRACKET_Z + 5.5))


def dish_mount():
    return v1.dish_mount().rotate((0, 0, 0), (0, 0, 1), 180).translate((DISH_X, DISH_Y, CAB_Z0 + CAB_H))


def dish():
    """On the mount's pin, which leans 30 degrees towards +y."""
    d = (0, math.sin(math.radians(30)), math.cos(math.radians(30)))
    base = (DISH_X, DISH_Y, CAB_Z0 + CAB_H + PLATE_H + 8)
    return v1.dish().rotate((0, 0, 0), (1, 0, 0), -30).translate(tuple(base[i] + 6 * d[i] for i in range(3)))


def side(shape, sd):
    return shape if sd > 0 else shape.mirror("XZ")


def fender(sd):
    """Wheel arch over the front wheel on side sd (+1 left): a hollow curved band, an
    outer face with the trim, open towards the truck. Prints lying on its outer face."""
    def build():
        t = FEN_T
        band, outline = fen_band(), fen_outline()
        skins = band.difference(outline.buffer(-t)).union(band.intersection(fen_clear().buffer(t)))
        f = None
        for poly in polys(skins):                     # outer and inner skin of the arch
            piece = side_slab(spoly(poly), FEN_IN, FEN_OUT)
            f = piece if f is None else f.union(piece)
        for poly in polys(band):                      # the outer face
            f = f.union(side_slab(spoly(poly), FEN_OUT - t, FEN_OUT))
        for poly in polys(fen_stripe(INLAY_CLEAR)) + polys(fen_marker(INLAY_CLEAR)):
            f = f.cut(side_slab(spoly(poly), FEN_OUT - INLAY_DEPTH, FEN_OUT + 1))
        for sl in fen_vents():
            f = f.cut(hole_y(FEN_OUT - t / 2, sl))
        for x, z in fen_ties():                       # pads that bolt to the truck body, nut pocket behind
            pad = outline.intersection(sbox(x - 7, z - 7, x + 7, z + 7))
            for poly in polys(pad):
                f = f.union(side_slab(spoly(poly), YS, FEN_IN + 8))
            f = f.cut(ycyl(x, z, YS - 1, FEN_IN + 9, M3_CLEAR))
            f = f.cut(cq.Workplane("XZ").center(x, z).polygon(6, NUT_AF / math.cos(math.pi / 6) + 0.3)
                      .extrude(NUT_T + 0.3).translate((0, FEN_IN + 8 + 0.01, 0)))
        return side(f, sd)
    return build


def fender_red(sd):
    def build():
        out = None
        for poly in polys(fen_stripe()):
            p = side_inlay(poly, FEN_OUT, 1, t=INLAY_DEPTH)       # flush: the fender prints on this face
            out = p if out is None else out.union(p)
        return side(out, sd)
    return build


def fender_yellow(sd):
    def build():
        return side(side_inlay(polys(fen_marker())[0], FEN_OUT, 1, t=INLAY_DEPTH), sd)
    return build


FLANGE_TOP = CAB_Z0 + SINK + FL_T

PARTS = {   # name: (builder, colour); every builder returns the part in place
    "body": (body, "black"),
    "shelf": (shelf, "black"),
    "cab": (cab, "black"),
    "roof": (roof, "black"),
    "dish_mount": (dish_mount, "black"),
    "seats": (seats, "red"),
    "body_red": (merged(front_bar, corner_block(1, 1), corner_block(-1, 1), corner_block(1, -1),
                        corner_block(-1, -1), rear_bumper), "red"),
    "body_yellow": (pods, "yellow"),
    "cab_yellow": (rear_grille, "yellow"),
    "pole": (pole, "red"),
    "dish": (dish, "red"),
    "handle_l": (handle(36, 0, 52, FLANGE_TOP), "yellow"),
    "handle_r": (handle(36, 0, -52, FLANGE_TOP), "yellow"),
    "tow_handle": (tow_handle, "yellow"),
    "roof_rail": (handle(RAIL_SPAN, RAIL_X, 0, CAB_Z0 + CAB_H, rot=90), "yellow"),
    "collar": (collar, "yellow"),
    "stud_test": (lambda: v1.stud_test().translate((0, 0, -50)), "black"),
}
for _sd, _n in ((1, "l"), (-1, "r")):
    PARTS[f"fender_{_n}"] = (fender(_sd), "black")
    PARTS[f"fender_{_n}_red"] = (fender_red(_sd), "red")
    PARTS[f"fender_{_n}_yellow"] = (fender_yellow(_sd), "yellow")
LOOSE = {"stud_test"}        # not part of the assembly

# turn each part from where it sits to how it prints: list of (axis, degrees)
X_, Y_ = (1, 0, 0), (0, 1, 0)
PRINT_ROT = {
    "handle_l": [(X_, 90)], "handle_r": [(X_, 90)], "roof_rail": [(Y_, 90)],
    "pole": [(X_, 90)], "dish": [(X_, 30), (X_, 180)],
}
# multi-colour objects: printed as one object, the extra parts in their own filament
GROUPS = {"body": ["body", "body_red", "body_yellow"], "cab": ["cab", "cab_yellow"]}
for _n, _deg in (("l", -90), ("r", 90)):
    GROUPS[f"fender_{_n}"] = [f"fender_{_n}", f"fender_{_n}_red", f"fender_{_n}_yellow"]
    PRINT_ROT[f"fender_{_n}"] = [(X_, _deg)]        # lying on its outer face, trim flush on the bed
IN_GROUP = {m: g for g, ms in GROUPS.items() for m in ms}
MULTI_SOLID = {"body_red", "body_yellow", "fender_l_red", "fender_r_red"}


def print_pose(name, shape, ref=None):
    """Turn a part to its print orientation. ref: the shape whose position sets the
    move (the main part of a multi-colour group), so the group's parts stay together."""
    rot = PRINT_ROT.get(IN_GROUP.get(name, name), [])

    def turn(s):
        for axis, deg in rot:
            s = s.rotate((0, 0, 0), axis, deg)
        return s
    bb = turn(ref if ref is not None else shape).val().BoundingBox()
    return turn(shape).translate((-bb.center.x, -bb.center.y, -bb.zmin))


def build_all():
    return {n: fn() for n, (fn, _) in PARTS.items()}


def main():
    out = HERE / "stl"
    out.mkdir(exist_ok=True)
    for f in out.glob("*.stl"):
        f.unlink()
    built = build_all()
    for name, part in built.items():
        g = IN_GROUP.get(name)
        p = print_pose(name, part, built[g] if g else None)
        cq.exporters.export(p, str(out / f"{name}.stl"), tolerance=0.05, angularTolerance=0.1)
        bb = p.val().BoundingBox()
        print(f"{name:15s} {PARTS[name][1]:6s} {bb.xlen:6.1f} x {bb.ylen:5.1f} x {bb.zlen:5.1f} mm")
    print(f"truck2: {BODY_L:g} x {BODY_W:g} footprint, {CAB_Z0 + CAB_H:g} mm to the roof")
    return built


if __name__ == "__main__":
    main()
