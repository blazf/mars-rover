# Electronics frame

A plain, open frame that holds the motor driver and the Pico board on the rover's deck. It's black only, and open on every side for wires and cooling. The decorated shell ([`../truck2`](../truck2)) comes later and screws onto the 4 lugs on the base.

| File | What |
|---|---|
| [`frame.py`](frame.py) | The model (CadQuery). Every size is a named constant at the top. |
| [`frame_check.py`](frame_check.py) | Checks that nothing hits the boards; writes `frame.glb` for [`viewer.html`](viewer.html). |
| [`frame.3mf`](frame.3mf) | **Print plate**: base and shelf on one P2S plate, a Bambu Studio project. |
| [`stl/`](stl/) | The same two parts as STL files. |

Rebuild after changing a number:

```bash
.venv-cad/bin/python hardware/frame/frame.py && .venv-cad/bin/python hardware/frame/frame_check.py \
  && .venv-cad/bin/python hardware/frame/plate.py
```

## Parts

| Part | Size (mm) | Notes |
|---|---|---|
| `base` | 122 × 112 × 40 | Flat plate with 4 driver standoffs, 4 pillars and 4 shell lugs. Prints flat with the pillars up. |
| `shelf` | 100 × 112 × 8 | Flat plate with the Pico board standoffs and wire slots. Prints flat with the standoffs up. |

Both parts print without supports in black PLA, about 75 g in all. Use 0.2 mm layers and 3 walls.

## Screws (DFDU M3 kit)

Every screw goes into a trapped nut, not into plastic, so the frame comes apart and goes back together as often as you like.

| Qty | Screw | Where | Nut |
|---|---|---|---|
| 4 | M3 × 10 | base → deck (holes 60 × 100 apart, on the deck's 10 mm grid) | under the deck |
| 4 | M3 × 10 | MDD20A → base standoffs | hex pocket under the base |
| 4 | M3 × 8 | shelf → pillars | slot near the top of each pillar, slides in from the side |
| 4 | M3 × 10 | Pico board → shelf standoffs | hex pocket under the shelf |

## Assembly

1. Press 4 nuts into the hex pockets under the base.
2. Bolt the base to the deck with 4 × M3 × 10, nuts under the deck. The deck holds the driver nuts in their pockets from then on.
3. Screw the MDD20A onto its 4 standoffs. Put the big terminal block on the side the battery and motor wires come from.
4. Slide a nut into the slot near the top of each pillar.
5. Press 4 nuts into the hex pockets under the shelf, then screw the Pico board on. Put the Pico's USB end towards an open side.
6. Feed the control wires down through the middle hole, then screw the shelf onto the pillars with 4 × M3 × 8.

To reach the driver, take out the 4 shelf screws and lift the shelf off. Leave the control wires long enough to fold the shelf to the side.
