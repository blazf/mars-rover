"""The two boards that go in the electronics box, as measured (mm).

    python hardware/mount/boards.py   # writes breakout.svg (MR-002), driver.svg (MR-003)

Board coordinates: origin at the top-left corner of the board, x to the
right, y down, as seen from above with the text the right way up.
"""

from datetime import date
from pathlib import Path

from blueprint import Sheet


class Board:
    def __init__(self, name, part, dwg, w, h, height, hole_d, hole_xs, hole_ys, notes):
        self.name, self.part, self.dwg = name, part, dwg
        self.w, self.h = w, h
        self.height = height            # tallest point, board standing on the table
        self.hole_d = hole_d
        self.hole_xs, self.hole_ys = hole_xs, hole_ys
        self.notes = notes

    def holes(self):
        return [(x, y) for x in self.hole_xs for y in self.hole_ys]


# JESSINIE screw-terminal expansion board for the Pico 2 W.
# Sketch: 15 + 3 (hole) + 19 + 3 (hole) + 15 = 55 mm down the short side,
# hole centres 23 mm apart; 65 mm apart along the long side (measured).
BREAKOUT = Board(
    name="PICO SCREW-TERMINAL BOARD", part="JESSINIE PICO GPIO EXPANSION", dwg="MR-002",
    w=73.0, h=55.0, height=17.0, hole_d=3.0,
    hole_xs=(4.0, 69.0),
    hole_ys=(16.0, 39.0),
    notes=["HEIGHT WITH THE PICO 2 W PLUGGED IN.",
           "SCREW TERMINALS ON BOTH LONG SIDES (WIRES OUT TOP + BOTTOM).",
           "PICO USB PORT AT THE LEFT END."],
)

# Cytron MDD20A motor driver. Ø3 holes in the corners, 1 mm of board between
# each hole and the edges, so hole centres are 1 + 1.5 = 2.5 mm in.
DRIVER = Board(
    name="MOTOR DRIVER", part="CYTRON MDD20A", dwg="MR-003",
    w=89.0, h=79.0, height=27.0, hole_d=3.0,
    hole_xs=(2.5, 86.5),
    hole_ys=(2.5, 76.5),
    notes=["HEIGHT = CAPACITORS / BIG TERMINAL BLOCK.",
           "TERMINALS STAY INSIDE THE BOARD OUTLINE.",
           "POWER + MOTOR WIRES: BIG BLACK TERMINAL EDGE.",
           "CONTROL WIRES: GREEN TERMINAL EDGE.",
           "KEEP AIR AROUND THE MOSFETS (HEAT)."],
)

M3_CLEARANCE = 3.4   # printed hole for an M3 screw
M3_TAP = 2.8         # printed hole an M3 screw self-taps into (or use a heat-set insert)


def fmt(v):
    return f"{v:g}"


def draw(board, k=2, oy=45):
    s = Sheet()
    s.border()
    ox = 60
    P = lambda x, y: (ox + x * k, oy + y * k)
    W, H = board.w * k, board.h * k
    s.rect(ox, oy, W, H)

    # ---------------- TOP VIEW --------------------------------------------
    r = board.hole_d / 2 * k
    for hx, hy in board.holes():
        cx, cy = P(hx, hy)
        s.circle(cx, cy, r)
        s.centermark(cx, cy, r + 2)
    for hy in board.hole_ys:
        s.line(ox - 3, P(0, hy)[1], ox + W + 3, P(0, hy)[1], 0.18, dash="6 1.2 1 1.2")
    for hx in board.hole_xs:
        s.line(P(hx, 0)[0], oy - 3, P(hx, 0)[0], oy + H + 3, 0.18, dash="6 1.2 1 1.2")

    x0, x1 = board.hole_xs
    y0, y1 = board.hole_ys
    s.dim_h(ox, P(x0, 0)[0], oy - 9, fmt(x0), from_y=(oy, P(0, y0)[1]))
    s.dim_h(P(x0, 0)[0], P(x1, 0)[0], oy - 9, fmt(x1 - x0), from_y=P(0, y0)[1])
    s.dim_h(P(x1, 0)[0], ox + W, oy - 9, fmt(board.w - x1), from_y=(P(0, y0)[1], oy))
    s.dim_h(ox, ox + W, oy - 20, fmt(board.w), from_y=oy)
    s.dim_v(oy, P(0, y0)[1], ox - 9, fmt(y0), from_x=(ox, P(x0, 0)[0]))
    s.dim_v(P(0, y0)[1], P(0, y1)[1], ox - 9, fmt(y1 - y0), from_x=P(x0, 0)[0])
    s.dim_v(P(0, y1)[1], oy + H, ox - 9, fmt(board.h - y1), from_x=(P(x0, 0)[0], ox))
    s.dim_v(oy, oy + H, ox - 20, fmt(board.h), from_x=ox)

    cx, cy = P(x1, y1)
    s.leader(cx + r * 0.707, cy + r * 0.707, ox + W + 12, cy + 14,
             [f"{len(board.holes())}× Ø{fmt(board.hole_d)} THRU", "MOUNTING HOLES (M3)"])

    s.text(ox + W / 2, oy + H / 2 - 2, board.part, size=5, bold=True)
    s.text(ox + W / 2, oy + H / 2 + 5, "COMPONENT SIDE UP", size=3.2)
    s.view_label(ox + W / 2, oy + H + 8, "TOP VIEW", f"{k}:1")

    # ---------------- SIDE VIEW (from the bottom edge) --------------------
    zt = board.height * k
    sy = oy + H + 20                 # top of the side view
    s.rect(ox, sy, W, zt)            # envelope: the space the board needs
    s.line(ox, sy + zt - 1.6 * k - 2, ox + W, sy + zt - 1.6 * k - 2, 0.18, dash="2 1")
    s.text(ox + W / 2, sy + zt / 2 + 1, "ENVELOPE (TALLEST PART)", size=3)
    s.dim_v(sy, sy + zt, ox - 9, fmt(board.height), from_x=ox)
    s.text(ox + W - 2, sy + zt - 1.6 * k - 3.2, "PCB", size=2.6, anchor="end")
    s.text(ox + W - 2, sy + zt - 1.2, "PINS UNDER THE BOARD", size=2.6, anchor="end")
    s.view_label(ox + W / 2, sy + zt + 8, "SIDE VIEW", f"{k}:1")

    # ---------------- notes + title block --------------------------------
    s.notes(272, 50, [
        "1. ALL DIMENSIONS IN MILLIMETRES.",
        f"2. HEIGHT {fmt(board.height)} mm FROM THE TABLE, INCL. PINS UNDER THE BOARD.",
        *[f"{i + 3}. {t}" for i, t in enumerate(board.notes)],
        "",
        "FOR THE PRINTED BOX:",
        f"  STANDOFFS ON {fmt(x1 - x0)} × {fmt(y1 - y0)} PATTERN,",
        f"  M3 SELF-TAP Ø{fmt(M3_TAP)} OR HEAT-SET INSERT.",
        f"  CLEAR SPACE ABOVE: {fmt(board.height)} + 3 mm.",
    ])
    s.title_block([
        ("PROJECT", "MARS ROVER"),
        ("DRAWING NO.", board.dwg),
        ("PART", board.part),
        ("QTY", "1"),
        ("SCALE", f"{k}:1"),
        ("UNITS", "mm"),
        ("DATE", date.today().isoformat()),
        ("REV", "B — HAND MEASURED"),
    ], (board.name, "OUTLINE, MOUNTING HOLES AND HEIGHT"))
    return s.svg()


if __name__ == "__main__":
    here = Path(__file__).parent
    for board, fname, top in ((BREAKOUT, "breakout.svg", 50), (DRIVER, "driver.svg", 36)):
        (here / fname).write_text(draw(board, oy=top))
        print("wrote", here / fname)
