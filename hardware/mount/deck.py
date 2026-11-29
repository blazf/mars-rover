"""Top deck of the Wild Thumper chassis: the hole grid the electronics box bolts to.

All sizes in mm, measured by hand. Values marked CHECK still need a ruler.

    python hardware/mount/deck.py     # writes deck.svg (blueprint drawing)

Coordinates: x runs along the rover (front/back), y across it (left/right).
Origin is the deck's corner.
"""

from datetime import date
from pathlib import Path

from blueprint import Sheet

DECK_WIDTH = 121.0      # across the rover, edge to edge (measured 12.1 cm)
DECK_LENGTH = None      # CHECK: not measured yet

HOLE_D = 4.0            # hole diameter (measured)
PITCH = 10.0            # hole centre to centre, both directions: 6 mm gap + 4 mm
                        # hole. Confirmed: 1st to 11th hole across = 100 mm.
ROWS = 11               # holes across the width (counted)
COLS = 20               # CHECK: holes along the length, not counted yet

SIDE_MARGIN = (DECK_WIDTH - (ROWS - 1) * PITCH) / 2   # edge to first hole centre = 10.5
END_GAP = 3.5           # CHECK: deck end to the first hole's edge (sketch)
END_MARGIN = END_GAP + HOLE_D / 2                      # deck end to first hole centre = 5.5

BOLT = "M3"             # M3 screws pass through the 4 mm holes


def holes():
    """(x, y) centre of every deck hole."""
    return [(END_MARGIN + c * PITCH, SIDE_MARGIN + r * PITCH)
            for c in range(COLS) for r in range(ROWS)]


def fmt(v):
    return f"{v:g}"


def drawing():
    s = Sheet()
    s.border()

    # ---------------- TOP VIEW, 1:1, broken after a few columns ----------
    ox, oy = 50, 52
    shown_cols = 13
    x_break = END_MARGIN + (shown_cols - 1) * PITCH + 5
    s.line(ox, oy, ox + x_break, oy)                       # far side edge
    s.line(ox, oy + DECK_WIDTH, ox + x_break, oy + DECK_WIDTH)  # near side edge
    s.line(ox, oy, ox, oy + DECK_WIDTH)                    # end edge
    s.break_v(ox + x_break, oy, oy + DECK_WIDTH)
    for c in range(shown_cols):
        for r in range(ROWS):
            cx, cy = ox + END_MARGIN + c * PITCH, oy + SIDE_MARGIN + r * PITCH
            s.circle(cx, cy, HOLE_D / 2)
            s.centermark(cx, cy, 0.9)
    # centre line of the deck
    s.line(ox - 4, oy + DECK_WIDTH / 2, ox + x_break + 6, oy + DECK_WIDTH / 2, 0.18, dash="6 1.2 1 1.2")
    s.text(ox + x_break + 7.5, oy + DECK_WIDTH / 2 + 1.1, "℄", size=3.6, anchor="start")

    # width chain on the left, overall further out
    first, last = oy + SIDE_MARGIN, oy + SIDE_MARGIN + (ROWS - 1) * PITCH
    s.dim_v(oy, first, ox - 9, fmt(SIDE_MARGIN), from_x=(ox, ox + END_MARGIN))
    s.dim_v(first, last, ox - 9, f"{ROWS - 1} × {fmt(PITCH)} = {fmt((ROWS - 1) * PITCH)}",
            from_x=ox + END_MARGIN)
    s.dim_v(last, oy + DECK_WIDTH, ox - 9, fmt(SIDE_MARGIN), from_x=(ox + END_MARGIN, ox))
    s.dim_v(oy, oy + DECK_WIDTH, ox - 19, fmt(DECK_WIDTH), from_x=ox)

    # pitch along the length on top
    c0, c1 = ox + END_MARGIN, ox + END_MARGIN + PITCH
    s.dim_h(c0, c1, oy - 9, fmt(PITCH), from_y=oy + SIDE_MARGIN)
    cl = ox + END_MARGIN + (shown_cols - 1) * PITCH
    s.dim_h(c1, cl, oy - 9, f"{shown_cols - 2} × {fmt(PITCH)} = {fmt((shown_cols - 2) * PITCH)}",
            from_y=oy + SIDE_MARGIN)
    s.dim_h(ox, ox + x_break + 3, oy - 19,
            f"LENGTH {fmt(DECK_LENGTH)}" if DECK_LENGTH else "LENGTH *", from_y=oy)

    # hole callout
    hx, hy = ox + END_MARGIN + 7 * PITCH, oy + SIDE_MARGIN + 9 * PITCH
    s.leader(hx + 1.4, hy + 1.4, hx + 22, oy + DECK_WIDTH + 14,
             [f"{ROWS} × {COLS}* HOLES Ø{fmt(HOLE_D)} THRU",
              f"ON {fmt(PITCH)} × {fmt(PITCH)} GRID"])

    # detail A marker
    s.circle(ox + 12, oy + 13, 15, 0.25, dash="3 1.5")
    s.text(ox + 12 - 13, oy + 13 - 13, "A", size=4.5, bold=True)

    s.view_label(ox + x_break / 2, oy + DECK_WIDTH + 30, "TOP VIEW", "1:1")

    # ---------------- DETAIL A, 3:1 ---------------------------------------
    k = 3
    dx, dy = 262, 52
    size = 28                       # mm of deck shown
    P = lambda x, y: (dx + x * k, dy + y * k)
    s.line(*P(0, 0), *P(size, 0))
    s.line(*P(0, 0), *P(0, size))
    # broken edges of the detail
    s.break_v(P(size, 0)[0], dy, dy + size * k)
    s.break_h(dy + size * k, dx, dx + size * k)
    for c in range(3):
        for r in range(2):
            cx, cy = P(END_MARGIN + c * PITCH, SIDE_MARGIN + r * PITCH)
            s.circle(cx, cy, HOLE_D / 2 * k)
            s.centermark(cx, cy, HOLE_D / 2 * k + 1.5)

    h0x, h0y = P(END_MARGIN, SIDE_MARGIN)
    h1x, _ = P(END_MARGIN + PITCH, SIDE_MARGIN)
    _, h1y = P(END_MARGIN, SIDE_MARGIN + PITCH)
    r = HOLE_D / 2 * k
    # along the length (top)
    s.dim_h(dx, h0x - r, dy - 8, f"{fmt(END_GAP)}*", from_y=(dy, h0y))
    s.dim_h(dx, h0x, dy - 17, f"{fmt(END_MARGIN)}*", from_y=(dy, h0y))
    s.dim_h(h0x, h1x, dy - 17, fmt(PITCH), from_y=(h0y, h0y))
    s.dim_h(h0x + r, h1x - r, h0y + PITCH * k / 2, f"{fmt(PITCH - HOLE_D)} GAP")
    # across (left)
    s.dim_v(dy, h0y, dx - 9, fmt(SIDE_MARGIN), from_x=(dx, h0x))
    s.dim_v(h0y, h1y, dx - 9, fmt(PITCH), from_x=(h0x, h0x))
    # hole size
    h2x, h2y = P(END_MARGIN + 2 * PITCH, SIDE_MARGIN + PITCH)
    s.leader(h2x + r * 0.707, h2y + r * 0.707, h2x + 14, h2y + 20,
             [f"Ø{fmt(HOLE_D)} THRU", f"{BOLT} CLEARANCE"])

    s.view_label(dx + size * k / 2, dy + size * k + 16, "DETAIL A", "3:1")

    # ---------------- notes + title block --------------------------------
    s.notes(262, 182, [
        "1. ALL DIMENSIONS IN MILLIMETRES.",
        f"2. HOLE GRID {fmt(PITCH)} × {fmt(PITCH)} mm, CONFIRMED: 1ST TO",
        f"    {ROWS}TH HOLE ACROSS = {fmt((ROWS - 1) * PITCH)} mm.",
        "3. * = NOT MEASURED YET, TO BE CHECKED.",
        f"4. ELECTRONICS BOX BOLTS TO THE GRID WITH {BOLT}.",
    ])
    s.title_block([
        ("PROJECT", "MARS ROVER"),
        ("DRAWING NO.", "MR-001"),
        ("PART", "WILD THUMPER 6WD TOP DECK"),
        ("MATERIAL", "METAL, BLACK"),
        ("SCALE", "1:1  ·  DETAIL 3:1"),
        ("UNITS", "mm"),
        ("DATE", date.today().isoformat()),
        ("REV", "A — HAND MEASURED"),
    ], ("CHASSIS TOP DECK", "HOLE GRID — MOUNTING REFERENCE"))
    return s.svg()


if __name__ == "__main__":
    path = Path(__file__).with_name("deck.svg")
    path.write_text(drawing())
    print("wrote", path)
