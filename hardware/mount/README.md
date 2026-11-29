# Electronics box: the truck

The motor driver and the Pico board live in a 3D-printed truck, designed from a kid's sketch: grill at the front, cab on top with LEGO minifig drivers, trap door and satellite dish on the roof, exhaust pipe hugging the cab on the right side. The cab front runs flush with the grill into a sloped windscreen; rounded corners, a light-line groove round the body, and a LEGO-stud rear deck behind the cab. Printed in red and black on a Bambu Lab P2S.

![Truck](truck-hero.png)

![Truck from four sides](truck-preview.png)

| File | What |
|---|---|
| [`truck.py`](truck.py) | The model (CadQuery). Every size is a named constant at the top. |
| [`truck_check.py`](truck_check.py) | Checks nothing collides (boards, seats, roof, figures) and draws `truck-hero.png` and `truck-preview.png`. |
| [`truck-red.3mf`](truck-red.3mf), [`truck-black.3mf`](truck-black.3mf) | **Print plates for Bambu Studio**: all parts of one colour laid out on the 256 × 256 bed. Open, pick the filament, slice. |
| [`stl/`](stl/) | The same parts as single STL files, already in print orientation. |
| [`truck.svg`](truck.svg) | Blueprint MR-004: side, front, top and 3D views with the main sizes and the deck bolt pattern. |
| [`truck-parts.svg`](truck-parts.svg) | Blueprint MR-005: every printed part, the screw list, assembly and how to open it. |
| [`truck_drawings.py`](truck_drawings.py) | Makes the two blueprints and the two print plates from the model. |
| [`deck.py`](deck.py), [`boards.py`](boards.py) | Measured sizes of the deck and the boards, used by the model; blueprints `deck.svg`, `breakout.svg`, `driver.svg`. |

Rebuild after changing a number:

```bash
python3.12 -m venv .venv-cad && .venv-cad/bin/pip install cadquery matplotlib
cd hardware/mount && ../../.venv-cad/bin/python truck.py && ../../.venv-cad/bin/python truck_check.py \
  && ../../.venv-cad/bin/python truck_drawings.py
```

## Parts to print

All parts print without supports. 0.2 mm layers, 3 walls, 15 % infill, PLA or PETG.

| Part | Colour | Size (mm) | Notes |
|---|---|---|---|
| `stud_test` | any | 32 × 8 | **Print first.** Studs are 4.75 / 4.80 / 4.85 / 4.90 mm (notch at the 4.75 end). Press a LEGO brick on each; set `STUD_D` in `truck.py` to the one that clicks best and rebuild. |
| `body` | red | 124 × 96 × 40 | Floor, walls, front grill with rounded corners, driver standoffs. |
| `cab` | black | 124 × 98 × 77 | Prints standing on its flange. Front flush with the grill, sloped windscreen, Pico board shelf, seat ledge, windows, exhaust socket, studded rear deck. |
| `seats` | red | 81 × 71 | Studs for the minifig drivers. |
| `roof` | black | 63 × 87 | Studs for add-ons, trap-door hole, exhaust ear. |
| `hatch` | red | 16 × 16 | Trap door, drops into the roof. |
| `exhaust` | red | 102 long | Lies on its flat side. |
| `dish_mount` | black | 16 × 16 × 17 | 2 × 2 LEGO base; clicks onto any roof studs. |
| `dish` | red | Ø34 | Prints rim down. Pushes onto the mount's pin. |

## Screws

Also in the [BOM](../../docs/bom.md#electronics-box-3d-printed-truck).

| Qty | Screw | Where |
|---|---|---|
| 4 | M3 × 10 + M3 nyloc nut | Body floor → deck. Use any 4 of the 6 holes; they sit on the deck's 10 mm grid. |
| 4 | M3 × 8 | MDD20A → body standoffs (self-tap into the plastic) |
| 4 | M3 × 8 | Pico board → cab standoffs |
| 4 | M3 × 12 | Cab flange → body corner posts |

The printed posts with screws replace the white nylon snap-in standoffs: printed snap clips that small break easily, and screws hold through the rover's bumps.

## Assembly

1. Bolt the **body** to the deck with 4 × M3 × 10 and nuts underneath. The grill faces forward.
2. Screw the **MDD20A** onto the 4 standoffs: big black terminal block towards the back, where the two big wire openings are. Motor and battery wires leave through those.
3. Screw the **Pico board** onto the cab's standoffs, Pico USB end towards the back (there is a USB hole in the back wall). Its wires drop through the slots beside both terminal rows into the body.
4. Feed the control wires down, put the **cab** on the body and screw its 4 flange corners down.
5. Drop in the **seats**, put the minifigs on, drop in the **roof** and the **hatch**.
6. Push the **exhaust** down through the roof ear into its socket on the cab, next to the cab wall.
7. Click the **dish mount** onto the roof studs and push the **dish** onto its pin.

To get at the Pico board: lift out the roof and the seats. To get at the driver: unscrew the 4 cab corners and lift the cab off.
