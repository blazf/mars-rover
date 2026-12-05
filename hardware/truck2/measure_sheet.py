"""MR-006: what to measure on the rover for the wheel fenders.

    .venv-cad/bin/python hardware/truck2/measure_sheet.py   # writes measure.svg (+ measure.png)

Shapes are schematic (from the published 420 x 300 x 130 mm, 120 mm wheels);
the letters are what to measure.
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "mount"))
from blueprint import Sheet, THIN, MEDIUM   # noqa: E402

K = 0.45                 # sheet mm per rover mm (schematic)
GROUND = 172.0           # sheet y of the ground line
WR, WW = 60.0, 60.0      # wheel radius, width
TRACK_IN = 90.0          # wheel inner face from the centre line
DECK_Z, DECK_HW, DECK_HL = 115.0, 60.5, 170.0
AXLES = (-150.0, 0.0, 150.0)
BODY_HL, BODY_HW, BODY_H, CAB_HW, CAB_TOP = 62.0, 58.0, 50.0, 44.0, 109.0
UP = 25.0                # suspension travel, drawn dashed


def front_view(s, cx):
    def P(y, z):
        return cx + y * K, GROUND - z * K

    s.line(*P(-175, 0), *P(175, 0), THIN)                                   # ground
    for sgn in (-1, 1):
        y0, y1 = sorted((sgn * TRACK_IN, sgn * (TRACK_IN + WW)))
        s.poly([P(y0, 0), P(y1, 0), P(y1, 2 * WR), P(y0, 2 * WR)])           # wheel, seen end on
        s.poly([P(y0, UP), P(y1, UP), P(y1, 2 * WR + UP), P(y0, 2 * WR + UP)], THIN, )
        s.el[-1] = s.el[-1].replace("/>", ' stroke-dasharray="1.5 1"/>')    # pushed up
        s.line(*P(sgn * TRACK_IN, 60), *P(sgn * DECK_HW, 60), THIN)          # suspension arm
    s.poly([P(-DECK_HW, 50), P(DECK_HW, 50), P(DECK_HW, DECK_Z - 3), P(-DECK_HW, DECK_Z - 3)], THIN)   # chassis
    s.poly([P(-DECK_HW, DECK_Z - 3), P(DECK_HW, DECK_Z - 3), P(DECK_HW, DECK_Z), P(-DECK_HW, DECK_Z)], MEDIUM)  # deck
    z1 = DECK_Z + BODY_H
    s.poly([P(-BODY_HW, DECK_Z), P(BODY_HW, DECK_Z), P(BODY_HW, z1), P(-BODY_HW, z1)])          # truck body
    s.poly([P(-CAB_HW, z1), P(CAB_HW, z1), P(CAB_HW - 9, DECK_Z + CAB_TOP), P(-CAB_HW + 9, DECK_Z + CAB_TOP)])
    s.text(*P(0, DECK_Z + 22), "TRUCK", size=3)
    s.text(*P(0, 78), "CHASSIS", size=2.6)

    # A: across the outside of the wheels
    s.dim_h(*[P(y, 0)[0] for y in (-150, 150)], GROUND + 12, "A", from_y=GROUND)
    # C: deck edge to the inner face of the wheel (right side)
    yC = P(0, 2 * WR + UP + 22)[1]
    s.dim_h(P(DECK_HW, 0)[0], P(TRACK_IN, 0)[0], yC, "C", from_y=(P(0, DECK_Z)[1], P(0, 2 * WR)[1]))
    # B: deck top to the wheel top (left side), and B2 with the wheel pushed up
    xb = P(-150, 0)[0] - 9
    s.dim_v(P(0, 2 * WR)[1], P(0, DECK_Z)[1], xb, "B", from_x=(P(-150, 0)[0], P(-DECK_HW, 0)[0]))
    s.dim_v(P(0, 2 * WR + UP)[1], P(0, DECK_Z)[1], xb - 9, "B2", from_x=(P(-150, 0)[0], P(-DECK_HW, 0)[0]))
    # G: ground to the deck top (right side)
    s.dim_v(P(0, DECK_Z)[1], GROUND, P(150, 0)[0] + 10, "G", from_x=P(DECK_HW, 0)[0])
    s.view_label(cx, GROUND + 26, "FRONT VIEW", "NONE — SCHEMATIC")


def side_view(s, cx):
    def P(x, z):
        return cx + x * K, GROUND - z * K

    s.line(*P(-225, 0), *P(225, 0), THIN)
    s.poly([P(-DECK_HL + 5, 50), P(DECK_HL - 5, 50), P(DECK_HL - 5, DECK_Z - 3), P(-DECK_HL + 5, DECK_Z - 3)], THIN)
    s.poly([P(-DECK_HL, DECK_Z - 3), P(DECK_HL, DECK_Z - 3), P(DECK_HL, DECK_Z), P(-DECK_HL, DECK_Z)], MEDIUM)
    for x in AXLES:
        s.circle(*P(x, WR), WR * K)
        s.circle(*P(x, WR + UP), WR * K, THIN, dash="1.5 1")
        s.centermark(*P(x, WR), 1.5)
    tx = 10.0                                   # truck centre on the deck (drawn guess)
    z1 = DECK_Z + BODY_H
    s.poly([P(tx - BODY_HL, DECK_Z), P(tx + BODY_HL, DECK_Z), P(tx + BODY_HL, z1), P(tx - BODY_HL, z1)])
    s.poly([P(tx - 48, z1), P(tx + 48, z1), P(tx + 34, DECK_Z + CAB_TOP), P(tx - 48, DECK_Z + CAB_TOP)])
    s.text(*P(tx, DECK_Z + 22), "TRUCK", size=3)
    s.text(*P(DECK_HL + 18, DECK_Z + 2), "FRONT →", size=2.6, anchor="start")
    # F: holes / slots on the side frame
    holes = [(-110, 85), (-40, 85), (40, 85), (110, 85)]
    for x, z in holes:
        s.circle(*P(x, z), 1.4, THIN)
    s.leader(*P(-110, 85), cx - 75, 40, ["F  HOLES / SLOTS ON THE SIDE FRAME:", "WHERE (FROM THE FRONT AXLE) AND SIZE"])

    # D: front axle to rear axle
    s.dim_h(P(-150, 0)[0], P(150, 0)[0], GROUND + 12, "D", from_y=P(0, WR)[1])
    # W: wheel diameter (check)
    xw = P(150 + WR, 0)[0] + 8
    s.dim_v(P(0, 2 * WR)[1], GROUND, xw, "W", from_x=P(150, 0)[0])
    # E: deck length; E2: deck front edge to truck front
    ye = P(0, DECK_Z + CAB_TOP + 20)[1]
    s.dim_h(P(-DECK_HL, 0)[0], P(DECK_HL, 0)[0], ye, "E", from_y=P(0, DECK_Z)[1])
    s.dim_h(P(tx + BODY_HL, 0)[0], P(DECK_HL, 0)[0], ye + 9, "E2", from_y=(P(0, DECK_Z + BODY_H)[1], P(0, DECK_Z)[1]))
    s.view_label(cx, GROUND + 26, "RIGHT SIDE VIEW", "NONE — SCHEMATIC")


def drawing():
    s = Sheet()
    s.border()
    front_view(s, 112)
    side_view(s, 300)
    rows = [
        ("A", "WIDTH ACROSS THE OUTSIDE OF THE WHEELS"),
        ("B", "DECK TOP TO WHEEL TOP (MINUS IF THE WHEEL IS LOWER)"),
        ("B2", "SAME, WHEEL PUSHED UP AS FAR AS THE SUSPENSION GOES"),
        ("C", "DECK EDGE TO THE INNER FACE OF THE WHEEL"),
        ("D", "FRONT AXLE TO REAR AXLE, CENTRE TO CENTRE"),
        ("E", "DECK LENGTH"),
        ("E2", "DECK FRONT EDGE TO WHERE THE TRUCK'S FRONT WILL BE"),
        ("G", "GROUND TO DECK TOP"),
        ("W", "WHEEL DIAMETER (CHECK, ABOUT 120)"),
        ("F", "SIDE-FRAME HOLES: FROM FRONT AXLE, HEIGHT, SIZE (A SKETCH IS FINE)"),
    ]
    x0, y0 = 16, 214
    s.text(x0, y0, "MEASURE, mm  (DASHED WHEELS = PUSHED UP)", size=3.8, anchor="start", bold=True)
    for i, (k, desc) in enumerate(rows):
        y = y0 + 6.5 + i * 6.0
        s.text(x0, y, k, size=3.4, anchor="start", bold=True)
        s.text(x0 + 9, y, desc, size=3.0, anchor="start")
        if k != "F":
            s.line(x0 + 128, y + 0.6, x0 + 158, y + 0.6, THIN)
            s.text(x0 + 160, y, "mm", size=2.8, anchor="start")
    s.title_block([
        ("PROJECT", "MARS ROVER"),
        ("DRAWING NO.", "MR-006"),
        ("PART", "WILD THUMPER 6WD — FOR FENDERS"),
        ("UNITS", "mm"),
        ("DATE", date.today().isoformat()),
        ("REV", "A — TO MEASURE"),
    ], ("ROVER MEASUREMENTS", "WHAT TO MEASURE FOR THE WHEEL FENDERS"))
    return s.svg()


if __name__ == "__main__":
    svg = HERE / "measure.svg"
    svg.write_text(drawing())
    png = HERE / "measure.png"
    subprocess.run(["rsvg-convert", "-w", "2400", "-o", str(png), str(svg)], check=True)
    print("wrote", svg, "and", png)
