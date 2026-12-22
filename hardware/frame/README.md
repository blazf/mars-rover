# Electronics frame

A plain, open frame that holds the motor driver and the Pico board on the rover's deck. It's black only, and open on every side for wires and cooling. The decorated shell ([`../truck2`](../truck2)) comes later and screws onto the 4 lugs on the base.

| File | What |
|---|---|
| [`frame.py`](frame.py) | The model (CadQuery). Every size is a named constant at the top. |
| [`frame_check.py`](frame_check.py) | Checks that nothing hits the boards; writes `frame.glb` for [`viewer.html`](viewer.html). |
| [`frame.3mf`](frame.3mf) | **Print plate**: base and shelf on one P2S plate, a Bambu Studio project. |
| [`guard.3mf`](guard.3mf) | **Print plate**: the top guard, on its own. |
| [`stl/`](stl/) | The same three parts as STL files. |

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
| `guard` | 100 × 112 × 35 | Roof over the Pico board for when the rover falls or rolls over, with a pocket for the buck converter underneath. Prints upside down (roof on the bed). |

All parts print without supports in PLA (we used black for base and shelf, yellow for the guard): about 75 g for base and shelf, up to 70 g for the guard. Use 0.2 mm layers and 3 walls (4 walls for the guard).

## Screws (DFDU M3 kit)

Every screw goes into a trapped nut, not into plastic, so the frame comes apart and goes back together as often as you like.

| Qty | Screw | Where | Nut |
|---|---|---|---|
| 4 | M3 × 10 | base → deck (holes 60 × 100 apart, on the deck's 10 mm grid) | under the deck |
| 4 | M3 × 10 | MDD20A → base standoffs | hex pocket under the base |
| 4 | M3 × 8 | shelf → pillars, **without** the guard | slot near the top of each pillar, slides in from the side |
| 4 | M3 × 12 | guard + shelf → pillars, **instead of** the M3 × 8 | the same nuts |
| 4 | M3 × 10 | Pico board → shelf standoffs | hex pocket under the shelf |

## Assembly

1. Press 4 nuts into the hex pockets under the base.
2. Bolt the base to the deck with 4 × M3 × 10, nuts under the deck. The deck holds the driver nuts in their pockets from then on.
3. Screw the MDD20A onto its 4 standoffs. Put the big terminal block on the side the battery and motor wires come from.
4. Slide a nut into the slot near the top of each pillar.
5. Press 4 nuts into the hex pockets under the shelf, then screw the Pico board on. Put the Pico's USB end towards an open side.
6. Feed the control wires down through the middle hole, then screw the shelf onto the pillars with 4 × M3 × 8.

To reach the driver, take out the 4 shelf screws and lift the shelf off. Leave the control wires long enough to fold the shelf to the side.

## Top guard

It goes onto the frame you already have; nothing else needs reprinting.

1. **Battery and USB unplugged.** Wrap the buck converter in heat-shrink or tape. Lay it in the pocket under the roof, wires out of the two ends, and hold it with a zip tie (up to 4 mm wide) through the two slots. The tie sits in a groove on top.
2. Take out the 4 M3 × 8 shelf screws, one corner at a time so the nuts stay in their slots.
3. Stand the guard on the shelf, a post over each pillar. It fits either way round: pick the way that puts the buck near the VSYS and GND terminals.
4. Drop an M3 × 12 down each post and tighten it with the long end of the 2.5 mm hex key. That one screw holds guard, shelf and base together. Do it by hand, not too tight.

Leave about 10 cm of slack in the buck wires, so the guard can be lifted off and laid beside the frame. The USB port stays reachable from the end.

The pocket is 26 × 18 × 8 mm. If the wrapped buck doesn't fit, change `BUCK_L`, `BUCK_W`, `BUCK_H` in `frame.py`.
