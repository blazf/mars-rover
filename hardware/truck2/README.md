# Truck 2: the decorated shell (parked)

The kid's second truck design, [`design-sheet.webp`](design-sheet.webp), rebuilt in CadQuery with real sizes. It's parked until there's more filament colour. For now the electronics sit in the plain black [frame](../frame).

The design is black, red and yellow, made for a multi-colour (AMS) print:
- **Body:** corner fenders with the bumper set back between them, yellow headlight pods, a camera housing and a red light bar.
- **Cab:** a bevelled lower box, then a raked upper cab with open windows, room for two seated minifigs, and a hex-grille roof with LEGO studs.
- **Extras:** curved wheel-arch fenders over the front wheels, an exhaust pole and a satellite dish.

Every screw goes into a trapped M3 nut.

**Before printing:** the body was designed to hold the boards itself, so it needs reworking to sit over the frame and screw onto the frame's 4 shell lugs.

| File | What |
|---|---|
| [`truck2.py`](truck2.py) | The model. Every part is built where it sits on the truck. |
| [`check2.py`](check2.py) | Fit check against the boards, minifigs and the measured wheels, at rest and pushed up. |
| [`export_glb.py`](export_glb.py), [`viewer.html`](viewer.html) | `truck2.glb` and a three.js viewer: `python3 -m http.server -d hardware/truck2`, then open `viewer.html`. |
| [`plates2.py`](plates2.py), [`bambu.py`](bambu.py) | The 4 print plates `truck2-plate-*.3mf`, saved as Bambu P2S projects with each part's colour already set: AMS slot 1 black, 2 red, 3 yellow. |
| [`measure_sheet.py`](measure_sheet.py) | MR-006, [`measure.png`](measure.png): what was measured on the rover for the fenders. |
| [`hunyuan.py`](hunyuan.py) | Image to 3D with Hunyuan 3D on Runware (key in `.env`). [`hunyuan-preview.png`](hunyuan-preview.png) shows its result; the 36 MB model file stays local. |

Rover measurements (MR-006):

| | |
|---|---|
| Width across the wheels | 300 mm |
| Wheels | Ø125 mm |
| Wheel top | 12 mm below the deck top; 25 mm above it when pushed fully up |
| Deck edge to wheel | 25 mm |
| Axles apart | 330 mm |
| Deck length | 385 mm |
